import os
import json

class ConfigHandler():
    def __init__(self,configPath,luaPath):
        self.port = int(os.environ.get("PORT","8059"))
        self.publicAccessKey = "public"
        self.luaPath = luaPath
        self.adminKeys = []
        self.bypassKeys = []
        self.forceHidden = False
        self.url = None
        self.defaultAccessLevel = 0
        self.loadConfig(configPath)

    def loadConfig(self,path): #May potentially raise a bunch of exceptions
        f = open(path)
        config = json.load(f)
        f.close()
        for key in config["adminKeys"]:
            duplicate = False
            invalid = False
            if key == self.publicAccessKey:
                invalid = True
            elif key in self.adminKeys:
                duplicate = True
            if duplicate:
                print("\033[33mDuplicate Admin Key Detected: Key \""+key+"\" is defined multiple times!\033[0m")
            elif invalid:
                print("\033[33mInvalid Admin Key Detected: Key \""+key+"\" is the public access key!\033[0m")
            else:
                self.adminKeys.append(key)
                print("Loaded Admin Key: \""+key+"\"")
        if "bypassKeys" in config:
            for key in config["bypassKeys"]:
                duplicate = False
                invalid = False
                match = False
                if key == self.publicAccessKey:
                    invalid = True
                elif key in self.adminKeys:
                    match = True
                elif key in self.bypassKeys:
                    duplicate = True
                if duplicate:
                    print("\033[33mDuplicate Bypass Key Detected: Key \""+key+"\" is defined multiple times!\033[0m")
                elif match:
                    print("\033[33mRedundant Bypass Key Detected: Key \""+key+"\" is an admin key!\033[0m")
                elif invalid:
                    print("\033[33mInvalid Bypass Key Detected: Key \""+key+"\" is the public access key!\033[0m")
                else:
                    self.bypassKeys.append(key)
                    print("Loaded Bypass Key: \""+key+"\"")
        if "forceHidden" in config:
            if config["forceHidden"] == True:
                self.forceHidden = True
                print("Gates are forced to hidden")
        elif "restrictDataAccess" in config:
            print("\033[33mWARNING: config item \"restrictDataAccess\" is deprecated! use \"forceHidden\" instead!\033[0m")
            if config["restrictDataAccess"] == True:
                self.forceHidden = True
                print("Gates are forced to hidden")
        if "connectionurl" in config:
            self.url = config["connectionurl"]
        if "defaultAccessLevel" in config:
            self.defaultAccessLevel = config["defaultAccessLevel"]

    def isAdmin(self,key):
        return key in self.adminKeys

    def isBypass(self,key):
        return (key in self.adminKeys) or (key in self.bypassKeys)

    def isPublic(self,key):
        return key == self.publicAccessKey