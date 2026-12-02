import asyncio
import os
from ConfigHandler import ConfigHandler
from UDHDSocket import UDHDSocket

async def main():
    projroot = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
    confPath = projroot+"/config/config.json"
    luaPath = projroot+"/lua/"
    try:
        config = ConfigHandler(confPath,luaPath)
    except:
        print("Error loading config.json")
        print("Attempting to load default.json")
        try:
            confPath = projroot+"/config/default.json"
            config = ConfigHandler(confPath,luaPath)
        except:
            print("Error loading default.json")
            print("Cannot Continue. Exiting...")
            return
    driver = UDHDSocket(config)
    await driver.serve()



if __name__ == "__main__":
    asyncio.run(main())