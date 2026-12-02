import asyncio
from ws_runner import ws_runner
from websockets.asyncio.server import serve
from urllib import parse
from LuaFileManager import LuaFileManager

class UDHDSocket():
    def __init__(self,config):
        self.stargates = []
        self.clients = []
        self.connections = []
        self.config = config
        self.luaFileManager = LuaFileManager(config.get_lua_dir())

    async def serve(self):
        await serve(self.socketHandler,"",config.get_port(),process_request=self.requestHandler)

    async def requestHandler(self,connection,request):
        print(request.path)
        if(request.path == "/installer.lua"):
            file = open(installerFilePath)
            filedata = file.read()
            file.close()
            return connection.respond(200,filedata)
        elif(request.path == "/client.lua"):
            file = open(luaFilePath)
            filedata = file.read()
            file.close()
            return connection.respond(200,filedata)
        elif(request.path != "/"):
            return connection.respond(404,"File Not Found")
        return None

    async def socketHandler(self,websocket):
        newSocket = ws_runner(websocket)
        self.connections.append(newSocket)
        await newSocket.send_msg("INPUT USER",self.generic_error_handler)
        msg = await newSocket.recv_one(self.generic_error_handler)
        if newSocket.status == "INIT":
            pass
        elif newSocket.status == "INIT_TIMEOUT":
            await newSocket.end("Init Timeout")
            self.connections.remove(newSocket)
        else:
            await newSocket.end()
            self.connections.remove(newSocket)
        pass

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