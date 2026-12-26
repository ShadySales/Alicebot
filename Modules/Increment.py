import asyncio
import Modules.coreUtils as coreUtils
import logging

# Set up logging
logging.basicguildConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def CmdletCountingIncrement(client, triggerMessage, args):
    logger.info(f"CountingIncrement called with args: {args}")
    
    if len(args) == 0:
        settings = client.guildConfig[triggerMessage.guild.id]["increment"]
        if not settings:
            await coreUtils.CmdletError(triggerMessage, [101])
            return
            
        if settings["enabled"]:
            await triggerMessage.reply("Counting channel Incrementation subsystem is currently active.")
            return
        else:
            await triggerMessage.reply("Counting channel Incrementation subsystem is currently inactive.")
            return

    if len(args) >= 1:
        cmd = args[0]
        if cmd == "on":
            await setIncrementOn(client, triggerMessage)
            return
        if cmd == "off":
            await setIncrementOff(client, triggerMessage)
            return
        if cmd == "channel":
            settings = client.guildConfig[triggerMessage.guild.id]["increment"]
            await triggerMessage.reply(f"Current counting channel is <#{settings['channel']}>.")
            return
        if cmd == "channel_set":
            if len(args) < 2:
                await coreUtils.CmdletError(triggerMessage, [101])
                return
            
            try:
                channelId = int(args[1].strip("<#>"))
            except (ValueError, TypeError):
                await coreUtils.CmdletError(triggerMessage, [100])
                return
            
            logger.info(f"Setting channel to {channelId}")
            await triggerMessage.reply("Please Wait.")
            
            if triggerMessage.guild.id not in client.guildConfig: # initialize default values
                client.guildConfig[triggerMessage.guild.id] = {}
                
            if "increment" not in client.guildConfig[triggerMessage.guild.id]: # initialize default values
                client.guildConfig[triggerMessage.guild.id]["increment"] = {
                    "enabled": True,
                    "maximum": 100,
                    "channel": 0
                }
                
                
            
            client.guildConfig[triggerMessage.guild.id]['increment']["channel"] = channelId
            
            await setIncrementOff(client, triggerMessage, verbose=False)
            await asyncio.sleep(10) # give the increment subroutine time to die naturally
            await setIncrementOn(client, triggerMessage, verbose=False)
            
            await triggerMessage.reply(f"Counting channel was successfully set to <#{client.guildConfig[triggerMessage.guild.id]['increment']['channel']}>.")
            return
    
    await coreUtils.CmdletError(triggerMessage, [100])

async def setIncrementOn(client, triggerMessage, verbose=True):
    settings = client.guildConfig[triggerMessage.guild.id]["increment"]
    if not settings:
        await coreUtils.CmdletError(triggerMessage, [101])
        return

    if settings["enabled"] == True:
        if verbose: await triggerMessage.reply(client.dict["increment"]["setOnAlready"])
        return
    
    settings["enabled"] = True
    asyncio.create_task(incrementFunction(client, triggerMessage.guild.id))
    if verbose: await triggerMessage.reply(client.dict["increment"]["setOnSucseed"])

async def setIncrementOff(client, triggerMessage, verbose=True):
    settings = client.guildConfig[triggerMessage.guild.id]["increment"]
    if not settings:
        await coreUtils.CmdletError(triggerMessage, [101])
        return

    if settings["enabled"] == False:
        if verbose: await triggerMessage.reply(client.dict["increment"]["setOffAlready"])
        return
    
    settings["enabled"] = False
    if verbose: await triggerMessage.reply(client.dict["increment"]["setOffSucseed"])

async def incrementFunction(client, guild):
    await client.wait_until_ready()
    settings = client.guildConfig[guild]["increment"]
    if not settings:
        logger.error(f"No settings found for guild {guild}")
        return

    channel = client.get_channel(settings["channel"])
    if not channel:
        logger.error(f"Could not find channel {settings['channel']}")
        return

    logger.info(f"Starting increment loop for guild {guild} on channel {channel.id}")
    
    while settings["enabled"]:
        await asyncio.sleep(6)
        
        try:
            async for message in channel.history(limit=1):
                content = message.content.strip()
                if not content:
                    continue
                
                num = int(content)
                
                if message.author.id == client.user.id:
                    logger.info("We sent previous message, skipping")
                    continue
                
                logger.info(f"Latest message is {num}")
                new_num = num + 1
                await channel.send(str(new_num))
                logger.info(f"Sent {new_num}")
                break
        except ValueError:
            logger.warning("Latest message was not an Int, skipping this cycle.")
        except Exception as e:
            logger.error(f"Error in increment loop: {e}")
            break
