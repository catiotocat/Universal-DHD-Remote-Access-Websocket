import asyncio
from ws_runner import ws_runner
from websockets.asyncio.server import serve

class UDHDSocket():
    def __init__(self,config):
        self.stargates = []
        self.clients = []
        self.config = config

    async def serve(self,port):
        await serve(self.socketHandler,"",port,process_request=self.requestHandler)

    async def requestHandler(self,connection,request):
        pass

    async def socketHandler(self,websocket):
        pass