import asyncio
import Modules.coreUtils as coreUtils

async def CmdletRmsg(client, triggerMessage, args, verbose=True):
    #deletes given message
    #control flow, if given a message id, remove it.
    #the -g flag should set it to be guild wide maybe don't do this actually, seems like a pain.
    #the -c (channel) flag should set it to search in a channel
    #the -t flag should delete all messages after a specified relitive time eg "-t 5 hours" would delete any messages sent after that time
    #the -at flag should delete messages from a given user. supports multiple users.

    #the -v flag should manually toggle verbosity


    #permissions check. this user should either have the server permission to delete messages, or a bot assigned permission. for now that bot assigned permission will just check if it's me.
    if not triggerMessage.author.name == "tenshukun" and not (triggerMessage.author.guild_permissions.delete_messages):
        coreUtils.CmdletError(triggerMessage, [105])
        return

    
        
    if "-v" in args: #check to see which channel we should be working in.
        idx = args.index("-c")
        channel = int(args[idx+1])
        try:
            channel = client.get_channel(channel)
        except Exception:
            await triggerMessage.reply("Invalid channel provided.")
            return
        
      
        
    else: #if not specified, channel is assumed to be the invoking channel.
        channel = triggerMessage.channel


    numDeletedMessages = 0

    #check to see if we are doing a simple single message deletion
    if len(args) == 1:
        message = await triggerMessage.channel.fetch_message(int(args[0]))
        try:
            await message.delete()
        except Exception as e:
            await triggerMessage.reply("Message deletion failed, likely due to Alice having insufficient permissions.")



async def CmdletNickname(client, triggerMessage, args):
    if not args:
        await coreUtils.CmdletError(triggerMessage, [102])
        return

    action = args[0].lower()
    
    # Security check: only allow certain users to change nicknames (e.g., admins or the owner)
    if triggerMessage.author.name != "tenshukun" and not (triggerMessage.author.guild_permissions.administrator or triggerMessage.author.guild_permissions.manage_nicknames):
        await coreUtils.CmdletError(triggerMessage, [105])
        return

    me = triggerMessage.guild.me

    def bot_can_change(target):
        # Discord lets any member change their own server nickname, so
        # MANAGE_NICKNAMES is only required when changing *another*
        # member's nickname. (A blanket check here blocked `nickname set`
        # for Alice's own nick on servers where the bot lacks the role.)
        if getattr(target, "id", None) == me.id:
            return True
        return me.guild_permissions.manage_nicknames

    target = None
    new_nick = None

    if action == "set":
        if len(args) >= 3 and (args[1].startswith("<@") or args[1].lstrip("@").isdigit()):
            # Case: !alice nickname set @User NewName
            # (args[1] may be a bare numeric user ID — that's the form the
            # agentic loop hands over. Before this it fell into the
            # "defaults to Alice" branch below, renaming Alice to the ID
            # string and silently dropping the real new nickname.)
            try:
                target_id = int(args[1].replace("<@", "").replace(">", "").replace("!", "").replace("@", ""))
                target = triggerMessage.guild.get_member(target_id)
                new_nick = args[2]
            except (ValueError, TypeError):
                await coreUtils.CmdletError(triggerMessage, [100])
                return
        elif len(args) >= 2:
            # Case: !alice nickname set NewName (defaults to Alice)
            target = triggerMessage.guild.me
            new_nick = args[1]
        else:
            await coreUtils.CmdletError(triggerMessage, [101])
            return
            
        if target:
            if not bot_can_change(target):
                await triggerMessage.reply("I do not have permission to manage nicknames in this server.")
                return
            try:
                await target.edit(nick=new_nick)
                await triggerMessage.reply(f"Nickname for {target.name} successfully set to {new_nick}.")
            except Exception as e:
                await triggerMessage.reply(f"Failed to set nickname: {e}")
        else:
            await coreUtils.CmdletError(triggerMessage, [103])
            return

    elif action == "remove":
        if len(args) >= 2 and (args[1].startswith("<@") or args[1].lstrip("@").isdigit()):
            # Case: !alice nickname remove @User
            # (args[1] may also be a bare numeric user ID, as the agentic
            # loop hands it over; `remove` takes no nickname, so a bare
            # number here is unambiguously a target ID.)
            try:
                target_id = int(args[1].replace("<@", "").replace(">", "").replace("!", "").replace("@", ""))
                target = triggerMessage.guild.get_member(target_id)
            except (ValueError, TypeError):
                await coreUtils.CmdletError(triggerMessage, [100])
                return
        elif len(args) >= 1:
            # Case: !alice nickname remove (defaults to Alice)
            target = triggerMessage.guild.me
        else:
            await coreUtils.CmdletError(triggerMessage, [101])
            return
            
        if target:
            if not bot_can_change(target):
                await triggerMessage.reply("I do not have permission to manage nicknames in this server.")
                return
            try:
                await target.edit(nick=None)
                await triggerMessage.reply(f"Nickname for {target.name} removed.")
            except Exception as e:
                await triggerMessage.reply(f"Failed to remove nickname: {e}")
        else:
            await coreUtils.CmdletError(triggerMessage, [103])
            return
    else:
        await coreUtils.CmdletError(triggerMessage, [102])
        return

    #(triggerMessage.author.guild_permissions.administrator or triggerMessage.author.guild_permissions.manage_nicknames)