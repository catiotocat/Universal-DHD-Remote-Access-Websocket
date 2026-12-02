import asyncio
from ws_runner import ws_runner
from websockets.asyncio.server import serve
from urllib import parse
from LuaFileManager import LuaFileManager
import json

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

    async def socketHandler(self,websocket):
        newSocket = ws_runner(websocket)
        print(f"Client connected: {newSocket.id}")
        self.connections.append(newSocket)
        await newSocket.send_msg("INPUT USER",self.generic_error_handler)
        msg = await newSocket.recv_one(self.generic_error_handler)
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
                except json.JSONDecodeError:
                    print(f"Bad Init Message: JSON Decode Error. Disconnecting client {newSocket.id}")
                    newSocket.end("Bad Init Message: JSON Decode Error. Disconnecting.")
                    self.connections.remove(newSocket)
            else:
                print(f"Bad Init Message: Incorrect Format. Disconnecting client {newSocket.id}")
                newSocket.end("Bad Init Message: Incorrect Format. Disconnecting.")
                self.connections.remove(newSocket)
        elif newSocket.status == "INIT_TIMEOUT":
            print(f"Init Timeout: {newSocket.id}")
            await newSocket.end("Init Timeout")
            self.connections.remove(newSocket)
        else:
            print(f"Init Failure: {newSocket.id}")
            await newSocket.end()
            self.connections.remove(newSocket)

    async def generic_error_handler(self,socket,ex):
        if socket.status == "INIT":
            if isinstance(ex,asyncio.TimeoutError):
                socket.status = "INIT_TIMEOUT"
            else:
                socket.status = "INIT_FAIL"
        pass

    async def generic_message_handler(self,socket,msg):
        pass

    async def generic_run_check(self,socket):
        if socket.status == "END":
            return False
        pass