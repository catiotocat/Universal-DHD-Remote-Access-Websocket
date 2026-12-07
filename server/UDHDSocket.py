import asyncio
from ws_runner import ws_runner
from websockets.asyncio.server import serve
from websockets import exceptions as websockets_exceptions
from urllib import parse
from LuaFileManager import LuaFileManager
import json
from Exceptions import MissingFieldError, BadTypeError
import copy
from gateDataHelpers import tryConvertGateData, decodeVars, tryConvertAncientData

class UDHDSocket():
    def __init__(self,config):
        self.stargates = []
        self.clients = []
        self.connections = []
        self.config = config
        self.luaFileManager = LuaFileManager(self.config.luaPath,self.config.url)

    async def serve(self):
        server = await serve(self.socketHandler,"",self.config.port,process_request=self.requestHandler)
        await server.serve_forever()

    async def requestHandler(self,connection,request):
        print(request.path)
        fullTest = parse.urlsplit(request.path)
        path = fullTest.path
        if(path == "/installer.lua"):
            return connection.respond(200,self.luaFileManager.getInstaller())
        elif(path == "/client.lua"):
            return connection.respond(200,self.luaFileManager.getClient())
        elif(path == "/get_all_connected"):
            queries = parse.parse_qs(fullTest.query)
            if not "key" in queries:
                resp = connection.respond(401,json.dumps({"status":401,"message":"'key' parameter is required"}))
                resp.headers["content-type"] = "application/json"
                return resp
            else:
                if self.config.isAdmin(queries["key"][0]):
                    data = []
                    for client in self.connections:
                        tstamp_connect = client.timestamp_connected
                        if tstamp_connect != None:
                            tstamp_connect = tstamp_connect.isoformat()
                        tstamp_msg = client.timestamp_lastmessage
                        if tstamp_msg != None:
                            tstamp_msg = tstamp_msg.isoformat()
                        
                        item = {
                            "id":client.id,
                            "status":client.status,
                            "extData":client.extData,
                            "useragent":str(client.useragent),
                            "remote":str(client.address),
                            "rawheaders":str(client.headers),
                            "timestamp_connected":tstamp_connect,
                            "timestamp_lastmessage":tstamp_msg
                        }
                        data.append(item)
                    resp = connection.respond(200,json.dumps(data))
                    resp.headers["content-type"] = "application/json"
                    return resp
                else:
                    resp = connection.respond(403,json.dumps({"status":403,"message":"Provided key is not an admin key"}))
                    resp.headers["content-type"] = "application/json"
                    return resp
        elif(path == "/command"):
                    queries = parse.parse_qs(fullTest.query)
                    if not "key" in queries or not "command" in queries or not "target" in queries:
                        resp = connection.respond(400,json.dumps({"status":400,"message":"missing a required parameter"}))
                        resp.headers["content-type"] = "application/json"
                        return resp
                    else:
                        keys = queries["key"]
                        is_user_admin = False
                        is_user_bypass = False
                        for key in keys:
                            if self.config.isAdmin(key):
                                is_user_admin = True
                            if self.config.isBypass(key):
                                is_user_bypass = True
                        extData = {
                            "keys": keys,
                            "raw": False,
                            "admin": is_user_admin,
                            "bypass": is_user_bypass,
                            "unsafe": False
                        }
                        if "parameter" in queries:
                            response = await self.commandHandler({
                                "id":str(keys),
                                "raw":False,
                                "extData":extData
                            },queries["target"][0],queries["command"][0],queries["parameter"][0])
                        else:
                            response = await self.commandHandler({
                                "id":str(keys),
                                "raw":False,
                                "extData":extData
                            },data["target"],data["command"])
                        decodedResp = json.loads(response)
                        resp = connection.respond(decodedResp["status"],response)
                        resp.headers["content-type"] = "application/json"
                        return resp
        elif(request.path != "/"):
            return connection.respond(404,"File Not Found")
        return None

    def decodeJSONMessage(self,msg):
        if not (msg.startswith("{") and msg.endswith("}")):
            return False, "Not a JSON table", None
        else:
            try:
                data = json.loads(msg)
            except json.JSONDecodeError:
                return False, "JSON Decode Error", None
            if not "type" in data:
                return False, "Type Field Missing", data
            return True, data["type"], data

    def createPermissionPacket(self,client_extdata):
        permissionPacket = {
            "type":"perms",
            "admin": client_extdata["admin"],
            "online": [],
            "allowed": []
        }
        for udhd in self.stargates:
            lv = self.checkPermissions(udhd.extData,client_extdata)
            if lv >= 1:
                permissionPacket["online"].append(udhd.id)
            if lv >= 2:
                permissionPacket["allowed"].append(udhd.id)
        return permissionPacket


    async def socketHandler(self,websocket):
        newSocket = ws_runner(websocket)
        print(f"Client connected: {newSocket.id}")
        self.connections.append(newSocket)
        await newSocket.send_msg("INPUT USER",self.error_handler)
        msg = await newSocket.recv_one(self.error_handler)
        if newSocket.status == "INIT":
            if msg == "-UPDATE" or msg == "-UPDATE_DEV":
                # Legacy Update
                print(f"{newSocket.id}: Handling Legacy Update")
                await self.luaFileManager.doLegacyUpdate(newSocket)
                if newSocket.status != "END":
                    await newSocket.end()
                self.connections.remove(newSocket)
                return
            else:
                success, info, data = self.decodeJSONMessage(msg)
                if not success:
                    if info == "Type Field Missing":
                        if "ws-key" in data:
                            #1.0 UDHD
                            if "controlState" in data:
                                key = parse.unquote_plus(data["ws-key"])
                                newSocket.extData = {
                                    "key": key,
                                    "rawkey": data["ws-key"],
                                    "public": self.config.isPublic(key),
                                    "data": None,
                                    "compat":1
                                }
                            else:
                                newSocket.extData = {
                                    "key": data["ws-key"],
                                    "rawkey": data["ws-key"],
                                    "public": self.config.isPublic(data["ws-key"]),
                                    "data": None,
                                    "compat":0,
                                    "compat_slot":data["slot"]
                                }
                            self.stargates.append(newSocket)
                            newSocket.status = "UDHD_RUN"
                            for client in self.clients:
                                perms = self.createPermissionPacket(client.extData)
                                await client.send_msg(json.dumps(perms),self.error_handler)
                            await newSocket.send_msg("-QUERY",self.error_handler)
                            await newSocket.recv_loop(self.run_check,self.message_handler,self.error_handler,timeout=30)
                            return
                        if "access_key" in data:
                            #2.0 UDHD?
                            key = parse.unquote_plus(data["access_key"])
                            newSocket.extData = {
                                "key": key,
                                "rawkey": data["access_key"],
                                "public": self.config.isPublic(key),
                                "data": None,
                                "compat":2
                            }
                            self.stargates.append(newSocket)
                            newSocket.status = "UDHD_RUN"
                            for client in self.clients:
                                perms = self.createPermissionPacket(client.extData)
                                await client.send_msg(json.dumps(perms),self.error_handler)
                            await newSocket.send_msg("-QUERY",self.error_handler)
                            await newSocket.recv_loop(self.run_check,self.message_handler,self.error_handler,timeout=30)
                            return

                    print(f"{newSocket.id}: Bad Init Message: {info}. Disconnecting.")
                    await newSocket.end(f"Bad Init Message: {info}. Disconnecting.")
                    self.connections.remove(newSocket)
                    return
                else:
                    try:
                        if info == "udhd_init":
                            #UDHD Handler
                            if not "access_key" in data:
                                raise MissingFieldError("access_key")
                            key = parse.unquote_plus(data["access_key"])
                            newSocket.extData = {
                                "key": key,
                                "rawkey": data["access_key"],
                                "public": self.config.isPublic(key),
                                "data": None,
                                "compat":None
                            }
                            self.stargates.append(newSocket)
                            newSocket.status = "UDHD_RUN"
                            for client in self.clients:
                                perms = self.createPermissionPacket(client.extData)
                                await client.send_msg(json.dumps(perms),self.error_handler)
                            await newSocket.send_msg("-QUERY",self.error_handler)
                            await newSocket.recv_loop(self.run_check,self.message_handler,self.error_handler,timeout=30)
                            return
                        elif info == "stargate":
                            #2.0 UDHD
                            if not "access_key" in data:
                                raise MissingFieldError("access_key")
                            key = parse.unquote_plus(data["access_key"])
                            newSocket.extData = {
                                "key": key,
                                "rawkey": data["access_key"],
                                "public": self.config.isPublic(key),
                                "data": None,
                                "compat":2
                            }
                            self.stargates.append(newSocket)
                            newSocket.status = "UDHD_RUN"
                            for client in self.clients:
                                perms = self.createPermissionPacket(client.extData)
                                await client.send_msg(json.dumps(perms),self.error_handler)
                            await newSocket.send_msg("-QUERY",self.error_handler)
                            await newSocket.recv_loop(self.run_check,self.message_handler,self.error_handler,timeout=30)
                            return
                        elif info == "client_init":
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
                                if rawMode:
                                    keys.append(parse.unquote_plus(key))
                                else:
                                    keys.append(key)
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
                            initPacket = {
                                "type":"stargates",
                                "stargates":[]
                            }
                            for udhd in self.stargates:
                                lv = self.checkPermissions(udhd.extData,newSocket.extData)
                                if lv != 0:
                                    initPacket["stargates"].append(self.createUDHDPacket(udhd,newSocket))
                            perms = self.createPermissionPacket(newSocket.extData)
                            await newSocket.send_msg(json.dumps(perms),self.error_handler)
                            await newSocket.send_msg(json.dumps(initPacket),self.error_handler)
                            await newSocket.recv_loop(self.run_check,self.message_handler,self.error_handler,timeout=30)
                            return
                        else:
                            raise BadTypeError(f"Type '{info}' is not valid for init.")
                    except (MissingFieldError, BadTypeError) as ex:
                        print(f"{newSocket.id}: Bad Init Message: {str(ex)} Disconnecting.")
                        await newSocket.end(f"Bad Init Message: {str(ex)} Disconnecting.")
                        self.connections.remove(newSocket)
                        return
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
                    if socket.extData["compat"] != None:
                        await socket.send_msg("-QUERY",self.error_handler)
                    else:
                        await socket.send_msg("-PING",self.error_handler)
                else:
                    socket.status = "UDHD_TIMEOUT"
                    print(f"{socket.id}: Timeout. Disconnecting.")
                    await socket.end("Timeout")
                    self.connections.remove(socket)
                    self.stargates.remove(socket)
                    for client in self.clients:
                        perms = self.createPermissionPacket(client.extData)
                        await client.send_msg(json.dumps(perms),self.error_handler)
            elif isinstance(ex,websockets_exceptions.ConnectionClosed):
                socket.status = "CLOSED"
                print(f"{socket.id}: Connection Closed. Session Ended.")
                await socket.end()
                self.connections.remove(socket)
                self.stargates.remove(socket)
                for client in self.clients:
                    perms = self.createPermissionPacket(client.extData)
                    await client.send_msg(json.dumps(perms),self.error_handler)
            else:
                socket.status = "UDHD_ERROR"
                print(f"{socket.id}: Unspecified Error. Disconnecting.")
                print(f"DETAILS: {type(ex)}: {ex}")
                await socket.end("Internal Server Error")
                self.connections.remove(socket)
                self.stargates.remove(socket)
                for client in self.clients:
                    perms = self.createPermissionPacket(client.extData)
                    await client.send_msg(json.dumps(perms),self.error_handler)
                raise ex
        elif socket.status == "CLIENT_RUN":
            if isinstance(ex,asyncio.TimeoutError):
                if not socket.pinged:
                    socket.pinged = True
                    await socket.send_msg(json.dumps({"type":"ping"}),self.error_handler)
                else:
                    socket.status = "CLIENT_TIMEOUT"
                    print(f"{socket.id}: Timeout. Disconnecting.")
                    await socket.end("Timeout")
                    self.connections.remove(socket)
                    self.clients.remove(socket)
            elif isinstance(ex,websockets_exceptions.ConnectionClosed):
                socket.status = "CLOSED"
                print(f"{socket.id}: Connection Closed. Session Ended.")
                await socket.end()
                self.connections.remove(socket)
                self.clients.remove(socket)
            else:
                socket.status = "CLIENT_ERROR"
                print(f"{socket.id}: Unspecified Error. Disconnecting.")
                print(f"DETAILS: {type(ex)}: {ex}")
                await socket.end("Internal Server Error")
                self.connections.remove(socket)
                self.clients.remove(socket)
                raise ex
        elif socket.status == "END":
            pass
        else:
            print(f"{socket.id}: Cannot Handle Exception: Unexpected Status. Re-Raising...")
            raise ex

    def checkPermissions(self,udhd_extdata,client_extdata):
        if client_extdata["admin"] and not client_extdata["unsafe"]:
            return 3
        elif (udhd_extdata["key"] in client_extdata["keys"]) or client_extdata["admin"] or udhd_extdata["public"]:
            return 2
        elif client_extdata["bypass"]:
            return 1
        else:
            if self.config.forceHidden:
                return 0
            if isinstance(udhd_extdata["data"],dict):
                if "udhd_info" in udhd_extdata["data"]:
                    if "hidden" in udhd_extdata["data"]["udhd_info"]:
                        if udhd_extdata["data"]["udhd_info"]["hidden"]:
                            return 0 #Respect the hidden flag if present
                if "session_info" in udhd_extdata["data"]:
                    if "access_level" in udhd_extdata["data"]["session_info"]:
                        if udhd_extdata["data"]["session_info"]["access_level"] <= 3:
                            return 0 #ContactsPlus or lower is always hidden
            else:
                return 0
            return 1

    def createUDHDPacket(self,source,target):
        if not "data" in source.extData:
            print(f"{source.id} has no data for {target.id}")
            return None
        if not isinstance(source.extData["data"],dict):
            print(f"{source.id} has bad data for {target.id}: {type(source.extData["data"])}")
            return None
        lv = self.checkPermissions(source.extData,target.extData)
        data = copy.deepcopy(source.extData["data"])
        if lv == 1:
            #Read-Only. Destroy IDC Code.
            if "udhd_info" in data:
                if "idc_code" in data["udhd_info"]:
                    del data["udhd_info"]["idc_code"]
        if target.extData["raw"]:
            if lv == 3:
                #add access key
                data["access_key"] = source.extData["rawkey"]
        else:
            data = decodeVars(data)
            if lv == 3:
                #add access key
                data["access_key"] = source.extData["key"]
        data["id"] = source.id
        return data

    def clientFromID(self,id):
        for client in self.connections:
            if client.id == id:
                return client
        return None

    async def commandHandler(self,origin,id,command,param=None):
        #handle command stuff
        target = self.clientFromID(id)
        if not target:
            print(f"{origin["id"]}: Command Error: Target does not exist. ({id})")
            return json.dumps({"type":"error","source":"command","status":404,"message":"Target does not exist"})
        elif target.status != "UDHD_RUN":
            print(f"{origin["id"]}: Command Error: Target's status is not UDHD_RUN ({target.id}, {target.status})")
            return json.dumps({"type":"error","source":"command","status":405,"message":"Target is not a running UDHD "})
        else:
            lv = self.checkPermissions(target.extData,origin["extData"])
            if lv <= 1:
                print(f"{origin["id"]}: Command Error: Client is not authorized to control this UDHD ({target.id})")
                return json.dumps({"type":"error","source":"command","status":403,"message":"You do not have permission to control this UDHD"})
            else:
                parameter = None
                if param != None:
                    if origin["raw"]:
                        parameter = parse.unquote_plus(param)
                    else:
                        parameter = param
                print(f"{origin["id"]}: Handling command: {command} with paramter {parameter} and target {target.id}")
                if target.extData["compat"] == 0:
                    slotStr = str(target.extData["compat_slot"])
                    if len(slotStr) == 1:
                        slotStr = "0"+slotStr
                    if command == 0: #Query
                        await target.send_msg(f"{slotStr}0-",self.error_handler)
                    elif command == 1: #Dial Normally. Requires 2 Commands for Older Units
                        await target.send_msg(f"{slotStr}A{parameter}",self.error_handler)
                        await target.send_msg(f"{slotStr}1-",self.error_handler)
                    elif command == 2: #Dial Instantly. Requires 2 Commands for Older Units
                        await target.send_msg(f"{slotStr}A{parameter}",self.error_handler)
                        await target.send_msg(f"{slotStr}3-",self.error_handler)
                    elif command == 3: #Cancel Dial
                        await target.send_msg(f"{slotStr}6-",self.error_handler)
                    elif command == 4: #Close Wormhole (why are these 2 switched on the old one...)
                        await target.send_msg(f"{slotStr}5-",self.error_handler)
                    elif command == 5: #Iris Toggle
                        await target.send_msg(f"{slotStr}4-",self.error_handler)
                    elif command == 6: #IDC Toggle
                        await target.send_msg(f"{slotStr}7-",self.error_handler)
                    elif command == 7: #IDC Code
                        await target.send_msg(f"{slotStr}B{parameter}",self.error_handler)
                    elif command == 8: #GDO Code
                        await target.send_msg(f"{slotStr}C{parameter}",self.error_handler)
                    elif command == 9: #DHD Dialing (Not Supported)
                        pass
                else:
                    if parameter:
                        finalMessage = str(command) + str(parameter)
                    else:
                        finalMessage = str(command)
                    await target.send_msg(finalMessage,self.error_handler)
                return json.dumps({"type":"success","source":"command","status":200,"message":"Command Sent"})

    async def message_handler(self,socket,msg):
        if socket.pinged:
            socket.pinged = False
        if socket.status == "UDHD_RUN":
            success, info, data = self.decodeJSONMessage(msg)
            if data != None:
                if socket.extData["compat"] == 0:
                    #really f*cking old format
                    data = tryConvertAncientData(data,self.config.defaultAccessLevel)
                    info = "stargate"
                    data["type"] = "stargate"

                elif socket.extData["compat"] == 1:
                    data = tryConvertGateData(data,self.config.defaultAccessLevel)
                    info = "stargate"
                    data["type"] = "stargate"
                elif socket.extData["compat"] == 2 and "access_key" in data:
                    del data["access_key"]
                    info = "stargate"
                    data["type"] = "stargate"
                if info == "stargate":
                    socket.extData["data"] = data
                    for client in self.clients:
                        lv = self.checkPermissions(socket.extData,client.extData)
                        if lv != 0:
                            data = self.createUDHDPacket(socket,client)
                            if data != None:
                                await client.send_msg(json.dumps(data),self.error_handler)
        elif socket.status == "CLIENT_RUN":
            success, info, data = self.decodeJSONMessage(msg)
            if success:
                if info == "command":
                    #handle command stuff
                    if not "target" in data or not "command" in data:
                        print(f"{socket.id}: Missing required fields for 'command' type")
                        await socket.send_msg(json.dumps({"type":"error","source":"command","status":400,"message":"Missing either 'target' or 'command' field."}),self.error_handler)
                    else:
                        if "parameter" in data:
                            response = await self.commandHandler({
                                "id":socket.id,
                                "raw":socket.extData["raw"],
                                "extData":socket.extData
                            },data["target"],data["command"],data["parameter"])
                        else:
                            response = await self.commandHandler({
                                "id":socket.id,
                                "raw":socket.extData["raw"],
                                "extData":socket.extData
                            },data["target"],data["command"])
                        await socket.send_msg(response,self.error_handler)

    async def run_check(self,socket):
        if socket.status == "END":
            return False
        else:
            return True