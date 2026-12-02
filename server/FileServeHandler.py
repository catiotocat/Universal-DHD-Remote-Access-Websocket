import asyncio

class FileServeHandler():
    def __init__(self,luaFolderPath):
        self.client = luaFolderPath+"client.lua"
        self.installer = luaFolderPath+"installer.lua"

    async def getFile(path):
        f = open(path)
        dat = f.read()
        f.close()
        return dat

    async def serve_via_websocket(self,websocket):
        await asyncio.sleep(1)
        try:
            await websocket.send(self.getFile(self.client))
        except:
            await websocket.send("ERROR: EXCEPTION OCCURRED")
        await asyncio.sleep(1)
        await websocket.close()

    