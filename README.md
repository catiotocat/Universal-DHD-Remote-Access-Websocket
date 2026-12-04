# Universal DHD Remote Access Websocket

 Remote Control System for Ancients of Resonite Stargate System

# Client Program

The client program (client.lua) is designed to be run through CraftOS-PC.  
You can download CraftOS-PC from https://www.craftos-pc.cc/  
An installer script is now available to help with setting up the program.
This can be downloaded automatically from the server.

To run the installer from the public instance, use the following command in CraftOS-PC:
```
wget run https://catio-api.merith.xyz/installer.lua
```
To run the installer from a local copy at the default url and port, use:
```
wget run http://localhost:8059/installer.lua
```
Note: if you have used this program before, you may need to manually clear the Websocket URL field for it to update.

# Server Program

The server program was designed to run in Python 3.13 and relies on the `websockets` library.  
The server will default to running at the following url: `ws://localhost:8059/`.

More documentation will be written in the future.
