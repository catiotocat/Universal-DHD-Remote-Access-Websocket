import asyncio
import uuid

class ws_runner():
    def __init__(self,websocket):
        self.websocket = websocket
        self.id = str(websocket.id)
        self.status = "INIT"
        self.address = websocket.remote_address
        self.extData = None
        self.pinged = False

    async def recv_loop(self,runcheck_handler,message_handler,error_handler,timeout=40):
        while await runcheck_handler(self):
            try:
                async with asyncio.timeout(timeout):
                    msg = await self.websocket.recv()
                    await message_handler(self,msg)
            except Exception as ex:
                await error_handler(self,ex)

    async def recv_one(self,error_handler,timeout=40):
        try:
            async with asyncio.timeout(timeout):
                msg = await self.websocket.recv()
                return msg
        except Exception as ex:
            await error_handler(self,ex)

    async def send_msg(self,message,error_handler):
        try:
            await self.websocket.send(message)
        except Exception as ex:
            await error_handler(self,ex)

    async def end(self,reason="None"):
        self.status = "END"
        try:
            await self.websocket.send(f"END: {reason}")
        except:
            pass
        try:
            await self.websocket.close()
        except:
            pass