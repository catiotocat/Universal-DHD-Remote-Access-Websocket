import asyncio
from ws_runner import ws_runner
from websockets.asyncio.server import serve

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
        newSocket.send_msg("INPUT USER")
        msg = await newSocket.recv_one()
        if newSocket.status == "INIT":
            pass
        else:
            newSocket.end()
        pass

    async def generic_error_handler(self,socket,ex):
        if socket.status == "INIT":
            socket.status = "INIT_FAIL"
        pass

    async def generic_message_handler(self,socket,msg):
        pass

    async def generic_run_check(self,socket):
        if socket.status == "END":
            return False
        pass