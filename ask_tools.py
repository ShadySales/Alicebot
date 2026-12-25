# Tool definitions for Alice's agentic ask loop (ask.py).
#
# Kept in a separate module so ask.py stays focused on the loop logic.
#
# TOOLS: name -> one-line description. Single source for both the prose
#        tool list in the system prompt and the schema descriptions below.
# TOOL_SCHEMAS: the OpenAI-style function tool list passed to ollama.chat.

TOOLS = {
    "get_config": "Retrieve the current configuration of the Alice bot.",
    "get_definitions": "Retrieve the command definitions for the Alice bot.",
    "execute_command": "Execute any Alice bot command (e.g. 'help', 'info', 'nickname set <@id> <name>', 'increment'). Use it when a request maps to a bot command. The 'increment' command controls the counting feature: 'increment on' and 'increment off' toggle it, 'increment channel' reports the current counting channel, and 'increment channel_set <channel_id>' retargets it - resolve the channel id with list_channels first. Parameters: 'command' (string), 'args' (list of strings).",
    "send_message": "Send a message to a channel immediately. It goes to the CURRENT channel unless 'channel' is given - a channel ID (bare or <#id>) or a channel name (resolve names/IDs with list_channels). Note: your final answer is ALSO sent to the current channel automatically, so never deliver the final answer with this tool and then repeat it as the final answer - that would post it twice. Parameters: 'content' (string), 'channel' (string, optional).",
    "search_channel_messages": "Search for messages in the current channel. Parameters: 'query' (string), 'limit' (integer, default 50).",
    "find_user": "Search this server's members by name, display name, or nickname (case-insensitive partial match). Use it to find a user's ID so you can use it as a <@id> target or with get_user_info - including for users not present in the recent channel history. Parameters: 'query' (string), 'limit' (integer, default 10).",
    "get_user_info": "Get the information of a user by their ID. Parameters: 'user_id' (string).",
    "get_server_info": "Get the information of a server by its ID. Parameters: 'guild_id' (string).",
    "list_channels": "List this server's channels (text and voice) by name (case-insensitive partial match), with their IDs and types. Use it to resolve a channel the user mentions to the ID that 'send_message', 'get_channel_messages', or 'increment channel_set' needs. Parameters: 'query' (string, optional), 'limit' (integer, default 25).",
    "get_channel_messages": "Pull the latest messages from any channel in this server. 'channel' is a channel ID (bare or <#id>) or a channel name (resolve with list_channels); omit it to read the current channel. Returns the most recent messages as '[author] content' lines. Parameters: 'channel' (string, optional), 'limit' (integer, default 20, max 100)."
}

def _tool(name, parameters):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": TOOLS[name],
            "parameters": parameters
        }
    }

def _param(name, type_, description):
    return {"type": type_, "description": description}

TOOL_SCHEMAS = [
    _tool("get_config", {"type": "object", "properties": {}}),
    _tool("get_definitions", {"type": "object", "properties": {}}),
    _tool("execute_command", {
        "type": "object",
        "properties": {
            "command": _param("command", "string", "The command name (e.g., 'help', 'info', 'save')."),
            "args": {"type": "array", "items": {"type": "string"}, "description": "The arguments for the command."}
        },
        "required": ["command", "args"]
    }),
    _tool("send_message", {
        "type": "object",
        "properties": {
            "content": _param("content", "string", "The content of the message to send."),
            "channel": _param("channel", "string", "Where to send it: a channel ID (bare or <#id>) or a channel name. Omit to send to the current channel.")
        },
        "required": ["content"]
    }),
    _tool("search_channel_messages", {
        "type": "object",
        "properties": {
            "query": _param("query", "string", "The text to search for in channel messages."),
            "limit": _param("limit", "integer", "Maximum number of matching messages to return (default 50).")
        },
        "required": ["query"]
    }),
    _tool("find_user", {
        "type": "object",
        "properties": {
            "query": _param("query", "string", "Name or partial name of the member to find."),
            "limit": _param("limit", "integer", "Maximum number of matches to return (default 10).")
        },
        "required": ["query"]
    }),
    _tool("get_user_info", {
        "type": "object",
        "properties": {
            "user_id": _param("user_id", "string", "The Discord user ID.")
        },
        "required": ["user_id"]
    }),
    _tool("get_server_info", {
        "type": "object",
        "properties": {
            "guild_id": _param("guild_id", "string", "The Discord guild ID.")
        },
        "required": ["guild_id"]
    }),
    _tool("list_channels", {
        "type": "object",
        "properties": {
            "query": _param("query", "string", "Channel name or partial name to match (omit to list all)."),
            "limit": _param("limit", "integer", "Maximum number of channels to return (default 25).")
        }
    }),
    _tool("get_channel_messages", {
        "type": "object",
        "properties": {
            "channel": _param("channel", "string", "Which channel to read: a channel ID (bare or <#id>) or a channel name. Omit to read the current channel."),
            "limit": _param("limit", "integer", "Maximum number of recent messages to return (default 20, max 100).")
        }
    }),
]
