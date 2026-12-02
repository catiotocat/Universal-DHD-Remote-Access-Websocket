import os
import json

class ConfigHandler():
    def __init__(self,configPath,luaPath):
        self.port = int(os.environ.get("PORT","8059"))
        self.publicAccessKey = "public"
        self.luaPath = luaPath
        f = open(configPath)
        config = json.load(f)
        f.close()
        