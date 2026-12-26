import asyncio
import ollama
import Modules.Increment as Increment
import Modules.coreUtils as coreUtils
import json
import importlib
import re
import discord
from unittest.mock import MagicMock, AsyncMock
import datetime
import os
import Modules.ask.ask_tools as ask_tools

LOG_FILE = "thinking.log"
LOG_ROTATE_BYTES = 5 * 1024 * 1024

def log_thinking(step_description, messages_snapshot, response_snapshot=None):
    try:
        if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > LOG_ROTATE_BYTES:
            os.replace(LOG_FILE, LOG_FILE + ".old")
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(LOG_FILE, "a") as f:
            f.write(f"--- {timestamp} ---\n")
            f.write(f"Step: {step_description}\n")
            f.write(f"Messages context: {json.dumps(messages_snapshot, indent=2, default=str)}\n")
            if response_snapshot:
                f.write(f"Response: {json.dumps(response_snapshot, indent=2, default=str)}\n")
            f.write("-" * 40 + "\n")
    except Exception as e:
        print(f"Failed to write thinking log: {e}")

def _get_alice_module():
    """Return the already-running Alice module without re-importing it.

    The bot is started with `python Alice.py`, so its module is `__main__`.
    A plain `import Alice` would re-execute the file (creating a second
    client and calling client.run() -> asyncio.run() inside the running
    event loop). In tests the module is imported as `Alice`.
    """
    import sys
    for name in ("Alice", "__main__"):
        module = sys.modules.get(name)
        if module is not None and hasattr(module, "CommandParseAndExecute"):
            return module
    importlib.import_module("Alice")
    return sys.modules["Alice"]

async def execute_command(client, triggerMessage, command, args):
    alice = _get_alice_module()

    mock_message = MagicMock(spec=discord.Message)
    mock_message.content = f"!alice {command} {' '.join(args)}"
    mock_message.reply = AsyncMock()

    # Carry the real triggering context into the fake message. Cmdlets act
    # on triggerMessage.author (permission checks) and triggerMessage.guild
    # (e.g. guild.me for self-nicknames); with plain MagicMock stand-ins the
    # actions silently no-op or fail on `await <MagicMock>`, and the blanket
    # "executed successfully" below made the model report false success.
    real_author = getattr(triggerMessage, "author", None)
    if real_author is not None:
        mock_message.author = real_author
    guild = getattr(triggerMessage, "guild", None)
    if guild is None:
        return f"Command '{command}' could not run: it requires a server context, but the triggering message is from a DM."
    mock_message.guild = guild

    try:
        await alice.CommandParseAndExecute(client, mock_message)
    except Exception as e:
        return f"Command '{command}' failed: {e}"

    # The cmdlet reports its result by replying to the (fake) message, so
    # inspect those replies and hand the model the actual outcome.
    replies = []
    for call in mock_message.reply.await_args_list:
        if call.args and isinstance(call.args[0], str):
            replies.append(call.args[0])

    if not replies:
        return f"Command '{command}' executed (no reply from the command)."

    text = " | ".join(replies)
    low = text.lower()
    if low.startswith("error") or "failed" in low or "do not have permission" in low:
        return f"Command '{command}' failed: {text}"
    return f"Command '{command}' executed successfully. Bot reply: {text}"

async def get_user_info(client, user_id):
    try:
        user = client.get_user(int(user_id))
        if user:
            return json.dumps({
                "id": str(user.id),
                "name": user.name,
                "username": user.name,
                "discriminator": user.discriminator,
                "avatar": user.avatar,
                "created_at": user.created_at
            }, default=str)
        return "User not found."
    except ValueError:
        return "Invalid user ID."

async def get_server_info(client, guild_id):
    try:
        guild = client.get_guild(int(guild_id))
        if guild:
            return json.dumps({
                "id": str(guild.id),
                "name": guild.name,
                "icon": guild.icon,
                "member_count": guild.member_count,
                "description": guild.description,
                "owner": guild.owner.name if guild.owner else None
            }, default=str)
        return "Guild not found."
    except ValueError:
        return "Invalid guild ID."

async def search_channel_messages(triggerMessage, query, limit=50):
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = 50
    query = (query or "").strip()
    if not query:
        return "Search query was empty."
    query_lower = query.lower()
    matches = []
    async for message in triggerMessage.channel.history(limit=500):
        if message.content and query_lower in message.content.lower():
            matches.append({
                "author": message.author.display_name,
                "content": message.content,
                "timestamp": str(message.timestamp)
            })
            if len(matches) >= limit:
                break
    if not matches:
        return f"No messages matching '{query}' were found."
    return json.dumps(matches, indent=2, default=str)

async def find_user(triggerMessage, query, limit=10):
    """Search this server's member list by name (case-insensitive substring).

    Returns matching users with their IDs, so the model can use them as
    <@id> command targets or with get_user_info — even for users who are
    not present in the recent channel history.
    """
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = 10
    query = (query or "").strip()
    if not query:
        return "Search query was empty."

    guild = getattr(triggerMessage, "guild", None)
    if guild is None:
        return "No server context available to search members in."

    query_lower = query.lower()
    matches = []
    try:
        members = list(guild.members)
    except Exception:
        members = []
    for member in members:
        name = str(getattr(member, "name", "") or "")
        display_name = str(getattr(member, "display_name", "") or "")
        nickname = str(getattr(member, "nickname", "") or "")
        if (query_lower in name.lower()
                or query_lower in display_name.lower()
                or query_lower in nickname.lower()):
            matches.append({
                "id": str(getattr(member, "id", "")),
                "name": name,
                "display_name": display_name,
                "nickname": nickname,
            })
        if len(matches) >= limit:
            break

    if not matches:
        return f"No members matching '{query}' found in this server."
    return json.dumps(matches, indent=2)

async def list_channels(triggerMessage, query="", limit=25):
    """List this server's channels (text and voice), optionally filtered by name.

    Returns channel names, their IDs, and their type, so the model can
    resolve a channel the user mentioned ("the #counting channel") to the
    ID that tools like 'send_message', 'get_channel_messages', or
    'increment channel_set' need.
    """
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = 25
    query = (query or "").strip()

    guild = getattr(triggerMessage, "guild", None)
    if guild is None:
        return "No server context available to list channels in."

    all_channels = []
    try:
        all_channels += [(c, "text") for c in (getattr(guild, "text_channels", []) or [])]
    except Exception:
        pass
    try:
        all_channels += [(c, "voice") for c in (getattr(guild, "voice_channels", []) or [])]
    except Exception:
        pass

    query_lower = query.lower()
    matches = []
    for channel, channel_type in all_channels:
        name = str(getattr(channel, "name", "") or "")
        if query_lower and query_lower not in name.lower():
            continue
        matches.append({"id": str(getattr(channel, "id", "")), "name": name, "type": channel_type})
        if len(matches) >= limit:
            break

    if not matches:
        return f"No channels matching '{query}' found in this server."
    return json.dumps(matches, indent=2)

def _resolve_channel(triggerMessage, channel_arg):
    """Resolve a channel target to a channel object.

    Accepts a numeric ID (bare or wrapped as <#id>) or a channel name
    (exact match first, then a unique partial match, case-insensitive).
    Returns (channel, None) on success or (None, error_message) on failure.
    """
    channel_arg = str(channel_arg or "").strip()
    if not channel_arg:
        return None, "No channel specified."
    guild = getattr(triggerMessage, "guild", None)
    if guild is None:
        return None, "No server context available to resolve the channel."

    channels = []
    try:
        channels += list(getattr(guild, "text_channels", []) or [])
    except Exception:
        pass
    try:
        channels += list(getattr(guild, "voice_channels", []) or [])
    except Exception:
        pass

    # Numeric ID, bare or in the <#id> mention form.
    id_match = re.search(r"#?(\d{15,})", channel_arg)
    if id_match:
        channel_id = int(id_match.group(1))
        for channel in channels:
            if int(getattr(channel, "id", 0) or 0) == channel_id:
                return channel, None
        return None, f"Channel with ID {channel_id} not found in this server. Use list_channels to see the available channels."

    # Name match: exact first, then unique partial.
    name = channel_arg.lstrip("#").strip().lower()
    for channel in channels:
        if str(getattr(channel, "name", "") or "").lower() == name:
            return channel, None
    partial = [c for c in channels if name in str(getattr(c, "name", "") or "").lower()]
    if len(partial) == 1:
        return partial[0], None
    if len(partial) > 1:
        names = ", ".join(str(getattr(c, "name", "") or "") for c in partial)
        return None, (f"Ambiguous channel name '{channel_arg}': it matches {names}. "
                      "Use the channel ID from list_channels instead.")
    return None, f"No channel matching '{channel_arg}' found in this server. Use list_channels to see the available channels."

async def get_channel_messages(triggerMessage, channel=None, limit=20):
    """Pull the latest messages from any channel in this server.

    'channel' is a numeric channel ID (bare or <#id>), a channel name, or
    omitted/empty for the channel the current conversation is in.
    Returns the most recent 'limit' messages as "[author] content" lines,
    oldest first.
    """
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = 20
    limit = max(1, min(limit, 100))

    if channel is None or not str(channel).strip():
        target = getattr(triggerMessage, "channel", None)
        if target is None:
            return "No channel context available."
    else:
        target, err = _resolve_channel(triggerMessage, channel)
        if err:
            return err

    lines = []
    try:
        async for msg in target.history(limit=limit):
            author = getattr(msg, "author", None)
            name = str(getattr(author, "display_name", "") or getattr(author, "name", "") or "unknown")
            lines.append(f"[{name}] {getattr(msg, 'content', '') or ''}")
    except Exception as e:
        return f"Could not read messages from #{getattr(target, 'name', 'unknown channel')}: {e}"

    if not lines:
        return f"No recent messages found in #{getattr(target, 'name', 'unknown channel')}."
    return "\n".join(lines)

# The model sometimes copies the "Name (id: ...): " label format it sees in
# the message history into its own replies ("Alice (id: 697...): hello").
# This matches such a prefix at the start of a reply so it can be stripped.
_HISTORY_LABEL_PREFIX = re.compile(r"^\s*@?[^:(]{1,40}?\s*\(id:\s*\d+\)\s*:\s*", re.IGNORECASE)

def strip_history_label_prefix(content):
    """Strip a leading 'Name (id: ...): ' prefix from a reply.

    Runs a few passes so doubled prefixes are removed too. If nothing is
    left after stripping (the reply *was* just the label), the original
    content is returned rather than an empty string.
    """
    if not isinstance(content, str):
        return content
    stripped = content
    for _ in range(3):
        new_stripped = _HISTORY_LABEL_PREFIX.sub("", stripped, count=1)
        if new_stripped == stripped:
            break
        stripped = new_stripped
    return stripped if stripped.strip() else content

def _normalize_for_compare(text):
    return re.sub(r"\s+", " ", (text or "").strip().lower())

def _is_duplicate_of(reply_content, already_sent):
    """True if reply_content repeats text already delivered via send_message.

    The model sometimes hands its answer to the send_message tool and then
    repeats the SAME text as its final content (its final message even says
    "the response is already sent"). The loop would then post the answer a
    second time. Catch both exact repeats and near-repeats (same text with
    a little extra glued on or around it).
    """
    candidate = _normalize_for_compare(reply_content)
    if not candidate:
        return False
    for sent in already_sent:
        sent_norm = _normalize_for_compare(sent)
        if not sent_norm:
            continue
        if candidate == sent_norm or candidate in sent_norm or sent_norm in candidate:
            return True
    return False

async def CmdletAsk(client, triggerMessage, args):
    # 1. Fetch the last 25 messages from the channel
    # Identify Alice's own messages by user id as well as the bot flag:
    # in some channels message.author.bot comes back False for the bot's
    # own messages, which broke the assistant/user role split below.
    try:
        self_id = client.user.id
    except Exception:
        self_id = None

    def is_self(message):
        if getattr(message.author, "bot", False):
            return True
        return self_id is not None and getattr(message.author, "id", None) == self_id

    history_messages = []
    known_users = {}  # display_name -> user id, for the roster in the system prompt
    async for message in triggerMessage.channel.history(limit=25):
        if not message.content:
            continue
        # Skip Alice's own error/failure replies so failed attempts
        # don't get re-fed into the context on the next question.
        if is_self(message) and (
            message.content.startswith("Error ")
            or "encountered an error" in message.content
            or "maximum number of tool iterations" in message.content
        ):
            continue
        # Determine if the message was from the bot or a human
        role = "assistant" if is_self(message) else "user"
        # Plain "Name: content" label. The model imitates message formats it
        # sees into its own replies — an inline "(id: ...)" label led it to
        # prefix real replies with "Alice (id: ...): ...". So the IDs go in
        # the system-prompt roster instead: every user in the conversation
        # (e.g. "change user B's nickname") stays targetable via <@id>,
        # without a label format for the model to copy.
        display_name = message.author.display_name
        author_id = getattr(message.author, "id", None)
        if author_id is not None and display_name:
            known_users[display_name] = author_id
        history_messages.append({'role': role, 'content': f"{display_name}: {message.content}"})

    # Reverse the list so it goes from oldest to newest
    history_messages.reverse()

    # 2. Construct the message list
    # We put the system prompt first, then the history, then the current message
    system_prompt = client.dict["ask"]["defaultPrompt"]

    # Tell the model exactly who sent the trigger message, including their
    # user ID. Without this, self-referential requests ("make my nickname
    # X") forced the model to ask the user for their own ID even though
    # triggerMessage.author already carries it.
    author = getattr(triggerMessage, "author", None)
    requester_id = getattr(author, "id", None) if author is not None else None
    if requester_id is not None:
        system_prompt += (
            f"\n\nThe user who sent this request is {getattr(author, 'display_name', 'Unknown')} "
            f"(username: {getattr(author, 'name', 'unknown')}, user ID: {requester_id}). "
            "When they refer to themselves (\"my nickname\", \"me\", \"my name\"), that user is the one "
            "to act on: use their user ID in command targets like <@123456789> instead of asking them for it."
        )

    # Roster of every user in the recent channel history, with their IDs, so
    # the model can target ANY of them (e.g. "change user B's nickname") as
    # <@id> without the IDs living inside the message labels themselves.
    if known_users:
        roster = ", ".join(f"{name} (id: {uid})" for name, uid in known_users.items())
        system_prompt += (
            f"\n\nUsers who spoke in this channel recently: {roster}. "
            "Use these IDs as <@id> targets when acting on a named user."
        )

    # Tool definitions live in ask_tools.py (single source for both the
    # prose list below and the JSON schema passed to ollama.chat).
    tool_description = "You have access to the following tools:\n"
    for name, desc in ask_tools.TOOLS.items():
        tool_description += f"- {name}: {desc}\n"

    # Build the JSON-schema tool list once; the schema is identical on
    # every iteration of the loop below.
    tools_schema = ask_tools.TOOL_SCHEMAS

    messages = [
        {'role': 'system', 'content': f"{system_prompt}\n\n{tool_description}\nUse the provided tools to complete your task. If a tool is needed, call it. When you have finished your task, provide the final answer.\nIf a request could be handled by a tool or a bot command, attempt it with the tool first instead of claiming you are unable to do it - your abilities may have changed since earlier messages. In your final answer, never prefix your message with an author name, @mention, or user ID, and never copy the 'Name: content' label format used by the message history; reply as yourself only."}
    ]

    messages.extend(history_messages)

    # Add the actual message that triggered the command
    user_input = triggerMessage.content
    messages.append({'role': 'user', 'content': user_input})

    # 3. Agentic Loop
    max_iterations = 25
    # Text already delivered to the channel via the send_message tool, so
    # the final-content reply can be suppressed when the model just repeats
    # it (which posts the same message twice).
    sent_via_tool = []
    for i in range(max_iterations):
        try:
            log_thinking(f"Iteration {i} - Before ollama.chat", messages)
            # ollama.chat is a blocking call; run it in a worker thread so
            # the event loop (and the Discord client) stays responsive.
            response = await asyncio.to_thread(
                ollama.chat,
                #model='gemma4:12b',
                model='qwen3.8:27b',
                messages=messages,
                tools=tools_schema,
            )

            # The installed ollama client returns a pydantic ChatResponse
            # (not a dict). Normalize once here so everything below can
            # treat the response as a plain dictionary.
            if not isinstance(response, dict):
                if hasattr(response, "model_dump"):
                    response = response.model_dump()
                else:
                    raise TypeError(f"Unexpected ollama response type: {type(response)!r}")

            log_thinking(f"Iteration {i} - After ollama.chat", messages, response)

            message = response.get("message")
            tool_calls = message.get("tool_calls") if isinstance(message, dict) else None

            if tool_calls:
                # Record the assistant's own tool call in the context. Without
                # this the model only ever sees results it never requested and
                # re-issues the same call forever (observed get_definitions loop).
                messages.append({
                    'role': 'assistant',
                    'content': message.get('content') or '',
                    'tool_calls': tool_calls
                })
                for tool_call in tool_calls:
                    if isinstance(tool_call, dict):
                        func = tool_call.get("function") or {}
                    else:
                        func = getattr(tool_call, "function", None) or {}
                    if isinstance(func, dict):
                        func_name = func.get("name")
                        func_args = func.get("arguments")
                    else:
                        func_name = getattr(func, "name", None)
                        func_args = getattr(func, "arguments", None)

                    # Some models return arguments as a JSON string
                    if isinstance(func_args, str):
                        try:
                            func_args = json.loads(func_args)
                        except (json.JSONDecodeError, ValueError):
                            func_args = {}
                    if not isinstance(func_args, dict):
                        func_args = {}

                    log_thinking(f"Iteration {i} - Tool call: {func_name}", messages, {"args": func_args})

                    result = ""
                    if func_name == "get_config":
                        result = str(client.config)
                    elif func_name == "get_definitions":
                        result = str(client.dict)
                    elif func_name == "execute_command":
                        result = await execute_command(client, triggerMessage, func_args.get('command'), func_args.get('args', []))
                    elif func_name == "send_message":
                        sent_content = func_args.get('content', '')
                        if isinstance(sent_content, str):
                            sent_content = strip_history_label_prefix(sent_content)
                        channel_target = func_args.get('channel')
                        if channel_target is not None and str(channel_target).strip():
                            # Send to a specific channel (ID or name) instead
                            # of the current one.
                            target, err = _resolve_channel(triggerMessage, channel_target)
                            if err:
                                result = err
                            elif not hasattr(target, "send"):
                                result = (f"#{getattr(target, 'name', 'channel')} is a voice channel; "
                                          "messages can only be sent to text channels.")
                            else:
                                await target.send(sent_content)
                                sent_via_tool.append(sent_content)
                                result = (f"Message sent successfully to #{getattr(target, 'name', 'channel')}. "
                                          "It is already visible there. "
                                          "Do not repeat that text in your final answer - if you have nothing "
                                          "new to add, keep your final answer to a one-line confirmation.")
                        else:
                            await triggerMessage.reply(sent_content)
                            sent_via_tool.append(sent_content)
                            # The model tends to repeat the sent text as its
                            # "final answer" too; tell it explicitly that the
                            # message is already out, and catch it below anyway.
                            result = ("Message sent successfully. It is already visible in the channel. "
                                      "Do not repeat that text in your final answer - if you have nothing "
                                      "new to add, keep your final answer to a one-line confirmation.")
                    elif func_name == "get_user_info":
                        result = await get_user_info(client, func_args.get('user_id'))
                    elif func_name == "get_server_info":
                        result = await get_server_info(client, func_args.get('guild_id'))
                    elif func_name == "search_channel_messages":
                        result = await search_channel_messages(triggerMessage, func_args.get('query'), func_args.get('limit', 50))
                    elif func_name == "find_user":
                        result = await find_user(triggerMessage, func_args.get('query'), func_args.get('limit', 10))
                    elif func_name == "list_channels":
                        result = await list_channels(triggerMessage, func_args.get('query', ''), func_args.get('limit', 25))
                    elif func_name == "get_channel_messages":
                        result = await get_channel_messages(triggerMessage, func_args.get('channel'), func_args.get('limit', 20))
                    else:
                        result = f"Unknown tool: {func_name}"

                    log_thinking(f"Iteration {i} - Tool result: {func_name}", messages, {"result": result})

                    # Feed the result back. Ollama's convention for tool
                    # results is role "tool" with the "tool_name" field.
                    messages.append({'role': 'tool', 'content': result, 'tool_name': func_name})

                # All tool calls for this turn have been answered; loop
                # back to the model with the results to get the final reply.
                continue
            else:
                reply_content = message.get('content') if isinstance(message, dict) else None
                if not reply_content:
                    reply_content = "I received an empty response from the model."
                # The model can copy the "Name (id: ...): " history label into
                # its own reply; strip it so the message goes out clean.
                if isinstance(reply_content, str):
                    reply_content = strip_history_label_prefix(reply_content)
                    if not reply_content.strip():
                        reply_content = "I received an empty response from the model."
                # The model sometimes delivers its answer with the send_message
                # tool AND then repeats the same text as the final content -
                # the loop would post it a second time. Suppress the dup.
                if isinstance(reply_content, str) and _is_duplicate_of(reply_content, sent_via_tool):
                    log_thinking("Final reply suppressed: duplicate of send_message content", messages, {"suppressed": reply_content})
                    return
                await triggerMessage.reply(reply_content)
                print(f"Response to {triggerMessage.author.display_name}: {reply_content}")
                return
        except Exception as e:
            print(f"Error during Ollama chat: {e}")
            await triggerMessage.reply(f"Sorry, I encountered an error while trying to process your request: {e}")
            return

    await triggerMessage.reply("I've reached the maximum number of tool iterations without completing the task.")
