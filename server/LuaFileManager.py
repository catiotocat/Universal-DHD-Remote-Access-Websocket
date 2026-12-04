import asyncio

class LuaFileManager():
    def __init__(self,lua_folder_path,server_url):
        self.basepath = lua_folder_path
        self.url = server_url

    def getClient(self):
        f = open(self.basepath+"client.lua")
        dat = f.read()
        f.close()
        return dat
    
    def getInstaller(self):
        f = open(self.basepath+"installer.lua")
        dat = f.read()
        f.close()
        if self.url != None:
            dat = f"SERVER_URL = \"{self.url}\"\n" + dat
        return dat

    async def doLegacyUpdate(self,socketObj):
        socketObj.status = "UPDATE"
        await asyncio.sleep(1)
        await socketObj.send_msg(self.getClient(),self.updateFailHandler)
        if socketObj.status == "UPDATE":
            await asyncio.sleep(1)
            await socketObj.end()
        else:
            await socketObj.end(socketObj.status)

    async def updateFailHandler(self,socket,ex):
        socket.status = "UPDATE_ERR"
        print("An exception occurred while handling legacy client update:")
        print(f"{type(ex)}: {ex}")
