import asyncio
from ws_runner import ws_runner
from websockets.asyncio.server import serve
from urllib import parse

class UDHDSocket():
    def __init__(self,config):
        self.stargates = []
        self.clients = []
        self.connections = []
        self.config = config

    async def serve(self,port):
        await serve(self.socketHandler,"",port,process_request=self.requestHandler)

    async def requestHandler(self,connection,request):
        pass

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