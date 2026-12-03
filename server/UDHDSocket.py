import asyncio
from ws_runner import ws_runner
from websockets.asyncio.server import serve
from websockets import exceptions as websockets_exceptions
from urllib import parse
from LuaFileManager import LuaFileManager
import json
from Exceptions import MissingFieldError, BadTypeError

class UDHDSocket():
    def __init__(self,config):
        self.stargates = []
        self.clients = []
        self.connections = []
        self.config = config
        self.luaFileManager = LuaFileManager(self.config.luaPath)

    async def serve(self):
        await serve(self.socketHandler,"",self.config.port,process_request=self.requestHandler)

    async def requestHandler(self,connection,request):
        print(request.path)
        if(request.path == "/installer.lua"):
            return connection.respond(200,self.luaFileManager.getInstaller())
        elif(request.path == "/client.lua"):
            return connection.respond(200,self.luaFileManager.getClient())
        elif(request.path != "/"):
            return connection.respond(404,"File Not Found")
        return None

    def decodeJSONMessage(self,msg):
        if not (msg.startswith("{") and msg.endswith("}")):
            return False, "Not JSON", None
        else:
            try:
                data = json.loads(msg)
                if not "type" in data:
                    raise MissingFieldError("type")
            except json.JSONDecodeError:
                return False, "JSON Decode Error", None
            except MissingFieldError:
                return False, "Type Field Missing", None
            return True, data["type"], data

    async def socketHandler(self,websocket):
        newSocket = ws_runner(websocket)
        print(f"Client connected: {newSocket.id}")
        self.connections.append(newSocket)
        await newSocket.send_msg("INPUT USER",self.error_handler)
        msg = await newSocket.recv_one(self.error_handler)
        if newSocket.status == "INIT":
            if msg == "-UPDATE" or msg == "-UPDATE_DEV":
                # Legacy Update
                print(f"Handling Legacy Update for client {newSocket.id}")
                await self.luaFileManager.doLegacyUpdate(newSocket)
                if newSocket.status != "END":
                    await newSocket.end()
                self.connections.remove(newSocket)
            elif msg.startswith("{") and msg.endswith("}"):
                try:
                    data = json.loads(msg)
                    if not "type" in data:
                        raise MissingFieldError("type")
                    if data["type"] == "udhd_init":
                        #UDHD Handler
                        if not "access_key" in data:
                            raise MissingFieldError("access_key")
                        if len(self.stargates) >= self.config.slotLimit:
                            print(f"Cannot initialize stargate {newSocket.id}: Limit reached. Disconnecting.")
                            await newSocket.end("Cannot initialize stargate: Limit reached.")
                            self.connections.remove(newSocket)
                        else:
                            key = parse.unquote_plus(data["access_key"])
                            newSocket.extData = {
                                "key": key,
                                "rawkey": data["access_key"],
                                "public": self.config.isPublic(key),
                                "data": None
                            }
                            self.stargates.append(newSocket)
                            newSocket.status = "UDHD_RUN"
                            await newSocket.send_msg("-QUERY")
                            await newSocket.recv_loop(self.run_check,self.message_handler,self.error_handler,timeout=40)
                    elif data["type"] == "client_init":
                        #client handler
                        if not "keys" in data:
                            raise MissingFieldError("keys")
                        rawMode = False
                        if "raw" in data:
                            rawMode = data["raw"]
                        unsafeMode = False
                        if "unsafe" in data:
                            unsafeMode = data["unsafe"]
                        is_user_admin = False
                        is_user_bypass = False
                        keys = []
                        for key in data["keys"]:
                            keys.append(parse.unquote_plus(key))
                        for key in keys:
                            if self.config.isAdmin(key):
                                is_user_admin = True
                            if self.config.isBypass(key):
                                is_user_bypass = True
                        newSocket.extData = {
                            "keys": keys,
                            "raw": rawMode,
                            "admin": is_user_admin,
                            "bypass": is_user_bypass,
                            "unsafe": unsafeMode
                        }
                        self.clients.append(newSocket)
                        newSocket.status = "CLIENT_RUN"
                        await newSocket.recv_loop(self.run_check,self.message_handler,self.error_handler,timeout=None)
                    else:
                        raise BadTypeError(f"Type '{data[type]}' is not valid for init.")
                except json.JSONDecodeError:
                    print(f"Bad Init Message: JSON Decode Error. Disconnecting client {newSocket.id}")
                    await newSocket.end("Bad Init Message: JSON Decode Error. Disconnecting.")
                    self.connections.remove(newSocket)
                except (MissingFieldError, BadTypeError) as ex:
                    print(f"Bad Init Message: {str(ex)} Disconnecting client {newSocket.id}")
                    await newSocket.end(f"Bad Init Message: {str(ex)} Disconnecting.")
                    self.connections.remove(newSocket)

            else:
                print(f"Bad Init Message: Incorrect Format. Disconnecting client {newSocket.id}")
                newSocket.end("Bad Init Message: Incorrect Format. Disconnecting.")
                self.connections.remove(newSocket)
        elif newSocket.status == "INIT_TIMEOUT":
            print(f"Init Timeout: {newSocket.id}")
            await newSocket.end("Init Timeout")
            self.connections.remove(newSocket)
        elif newSocket.status == "CLOSED":
            print(f"Early Closure: {newSocket.id}")
            await newSocket.end()
            self.connections.remove(newSocket)
        else:
            print(f"Init Failure: {newSocket.id}")
            await newSocket.end()
            self.connections.remove(newSocket)

    async def error_handler(self,socket,ex):
        if socket.status == "INIT":
            if isinstance(ex,asyncio.TimeoutError):
                socket.status = "INIT_TIMEOUT"
            elif isinstance(ex,websockets_exceptions.ConnectionClosed):
                socket.status = "CLOSED"
            else:
                socket.status = "INIT_FAIL"
        elif socket.status == "UDHD_RUN":
            if isinstance(ex,asyncio.TimeoutError):
                if not socket.pinged:
                    socket.pinged = True
                    socket.send_msg("-PING",self.error_handler)
                else:
                    socket.status = "UDHD_TIMEOUT"
                    print(f"UDHD client {socket.id} Timeout. Disconnecting.")
                    await socket.end("Timeout")
                    self.connections.remove(socket)
                    self.stargates.remove(socket)
            elif isinstance(ex,websockets_exceptions.ConnectionClosed):
                socket.status = "CLOSED"
                print(f"UDHD client {socket.id} Closed. Session Ended.")
                await socket.end()
                self.connections.remove(socket)
                self.stargates.remove(socket)
            else:
                socket.status = "UDHD_ERROR"
                print(f"UDHD client {socket.id} Unspecified Error. Disconnecting.")
                print(f"DETAILS: {type(ex)}: {ex}")
                await socket.end("Internal Server Error")
                self.connections.remove(socket)
                self.stargates.remove(socket)
        elif socket.status == "CLIENT_RUN":
            if isinstance(ex,asyncio.TimeoutError):
                if not socket.pinged:
                    socket.pinged = True
                    socket.send_msg(json.dumps({"type":"ping"}),self.error_handler)
                else:
                    socket.status = "CLIENT_TIMEOUT"
                    print(f"Client {socket.id} Timeout. Disconnecting.")
                    await socket.end("Timeout")
                    self.connections.remove(socket)
                    self.clients.remove(socket)
            elif isinstance(ex,websockets_exceptions.ConnectionClosed):
                socket.status = "CLOSED"
                print(f"Client {socket.id} Closed. Session Ended.")
                await socket.end()
                self.connections.remove(socket)
                self.clients.remove(socket)
            else:
                socket.status = "CLIENT_ERROR"
                print(f"Client {socket.id} Unspecified Error. Disconnecting.")
                print(f"DETAILS: {type(ex)}: {ex}")
                await socket.end("Internal Server Error")
                self.connections.remove(socket)
                self.clients.remove(socket)
        elif socket.status == "END":
            pass
        else:
            print("Cannot Handle Exception: Unexpected Status. Re-Raising...")
            raise ex

    def checkPermissions(self,udhd_extdata,client_extdata):
        if client_extdata["admin"] and not client_extdata["unsafe"]:
            return "admin"
        elif udhd_extdata["key"] in client_extdata["keys"] or client_extdata["admin"]:
            return "full"
        elif client_extdata["bypass"]:
            return "read"
        else:
            return "none"

    async def sendUDHDPacket(self,msg,lv,raw):
        pass

    async def message_handler(self,socket,msg):
        if socket.pinged:
            socket.pinged = False
        if socket.status == "UDHD_RUN":
            for client in self.clients:
                lv = self.checkPermissions(self.extData,client.extData)
                await self.sendUDHDPacket(msg,lv,client["raw"])
        elif socket.status == "CLIENT_RUN":
            pass
        pass

    async def run_check(self,socket):
        if socket.status == "END":
            return False
        else:
            return True