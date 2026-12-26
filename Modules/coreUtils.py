import asyncio
import yaml

async def CmdletError(triggerMessage, args):
    if len(args) == 0:
            args = [-1]
   
    
    match args[0]:
        case 100:
            await triggerMessage.reply("Error 100: Malformed Command input.")
            return
        case 101:
            await triggerMessage.reply("Error 101: Missing Command input.")
            return
        case 102:
            await triggerMessage.reply("Error 102: Unknown Command input.")
            return
        case 103: 
            await triggerMessage.reply("Error 103: Unknown Argument input.")


        case 105:
            await triggerMessage.reply("Error 105: Insufficient Authority to perform action.")

        
        case _:
            await triggerMessage.reply("Error -1: An unknown error has occoured.")
            return

async def CmdletInfo(triggerMessage, args):
    await triggerMessage.reply("Alice Machine Operator V0.1\nProduct of Saline Industries.")
    return
    #todo, returns system info such as version and uptime.

async def CmdletSave(triggerMessage, args, client):
    await triggerMessage.reply("Please wait, saving config to file.")
    code = await saveConfig(client)
    if code == 0:
        await triggerMessage.reply("Save Complete.")
    else:
        await triggerMessage.reply(f"Error saving to file: {code}")

async def saveConfig(client):
    try:
        with open("config.yaml", "w", encoding="utf-8") as file:
            yaml.safe_dump(client.config, file, sort_keys=False)
            return 0
    except Exception as e:
        print(f"Error saving config: {e}")
        return 1

async def CmdletHelp(triggerMessage, args, client):
    if len(args) == 0:
        args = ["help","default"]
    if len(args) == 1:
        args.append("default")
    
    await triggerMessage.reply(client.dict[args[0]]["help"][args[1]])









#async def CmdletHelp(triggerMessage, args, client):
#    if len(args) == 0:
#        args = ["help"]
#    args[0] = args[0].lower()
#    match args[0]:
#        case "help":
#            await triggerMessage.reply("Help Command.\nProvides details on avalible commands and their features.\nProvide a command as an argument to see it's details.\nDo 'help commandList' for a list of possible commands.")
#            return
#        
#        case "countingincrement" | "increment":
#            await triggerMessage.reply("Controls the Counting channel incrementation feature.\nThis feature will automatically inciment the value in the counting channel when possible.\nAvalible subcommands: Toggle, On, Off.")
#            return
#
#        case "commandlist":
#            await triggerMessage.reply("Commands are not case sensitive. Entries proceeding an asterisk are alias's of previous entries.\nAvalible commands: Help, CountingIncrement, *Increment, Info.")
#            return
#
#
#        case _:
#            await CmdletError(triggerMessage, [100])
#            return