import discord
import time
import asyncio
import yaml
import os
import shlex

import Increment
import coreUtils
import ask
import GuildMgmnt

#todo, move all definitions to yaml file.

class MyClient(discord.Client):
    async def on_ready(self):
        print('Logged on as', self.user)

    async def setup_hook(self):
        


        with open("config.yaml", "r", encoding="utf-8") as file:
            self.config = yaml.safe_load(file) or {}

        with open("definitions.yaml", "r", encoding="utf-8") as file:
            self.dict = yaml.safe_load(file) or {}
        
        self.incrementSettings = self.config["increment"]
        
        for i in self.incrementSettings:
            asyncio.create_task(Increment.incrementFunction(self, i))
            

    async def on_message(self, message):
       
        if not message.content.startswith("!alice"): #maybe this should be a mention of the current user id instead?
            return
        await CommandParseAndExecute(self, message)
     
        
        
        

            
async def CommandParseAndExecute(client, command):
    cmdlet = shlex.split(command.content)
    cmdlen = len(cmdlet)
    args = []
    if cmdlen == 1:
        await coreUtils.CmdletError(command, [101])
        return
    if cmdlen == 2:
        cmd = cmdlet[1]
        #args absent, not set
    if cmdlen > 2:
        cmd = cmdlet[1]
        args = cmdlet[2:]
    
    match cmd.lower():
        case "help":
            await coreUtils.CmdletHelp(command, args, client)
            return
        case "countingincrement" | "increment":
            await Increment.CmdletCountingIncrement(client, command, args)
        case "info":
            await coreUtils.CmdletInfo(command, args)
            return
        case "save":
            await coreUtils.CmdletSave(command, args, client)
            return
        case "ask":
            await ask.CmdletAsk(client, command, args)
            return
        case "nickname" | "nick":
            await GuildMgmnt.CmdletNickname(client, command, args)
            return
        case "rmsg":
            await GuildMgmnt.CmdletRmsg(client, command, args)
            return
        
        case _:
            #await ask.CmdletAsk(client, command, args) # we default to 'ask'ing.
            await coreUtils.CmdletError(command, [102])
            return
        

            














if __name__ == "__main__":
    intents = discord.Intents.default()
    intents.message_content = True
    intents.members = True
    intents.presences = True
    
    
    
    client = MyClient(intents=intents)

    # Load token from environment variable for security
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        print("Error: DISCORD_TOKEN not found in environment variables.")
        exit(1)
    
    
    

    client.run(token)

    print("client dead!")
