import asyncio
import json
import unittest
from unittest.mock import MagicMock, AsyncMock, patch
import sys
import os

# Add current directory to sys.path
sys.path.append(os.getcwd())

# Set a dummy DISCORD_TOKEN to prevent Alice.py from exiting
os.environ["DISCORD_TOKEN"] = "dummy_token"

# Mock discord.Client.run before importing Alice to prevent it from trying to connect
import discord
discord.Client.run = MagicMock()

import Alice
import Modules.Increment as Increment
import Modules.ask.ask as ask

class TestCmdletAsk(unittest.IsolatedAsyncioTestCase):
    async def test_cmdlet_ask_loop(self):
        # Mock client
        client = MagicMock()
        client.dict = {
            "ask": {
                "defaultPrompt": "You are a helpful assistant."
            },
            "definitions": {"help": "help description"}
        }
        client.config = {"some": "config"}

        # Mock triggerMessage
        triggerMessage = MagicMock()
        triggerMessage.content = "!alice help me"
        triggerMessage.author.display_name = "TestUser"
        
        async def mock_history(limit):
            yield MagicMock(author=MagicMock(bot=False), content="Previous message", display_name="User1")
            yield MagicMock(author=MagicMock(bot=False), content="Another message", display_name="User2")

        triggerMessage.channel.history = mock_history
        triggerMessage.reply = AsyncMock()

        # Mock ollama.chat
        with patch('ollama.chat') as mock_chat:
            # First call: tool call
            # Second call: final response
            mock_chat.side_effect = [
                {
                    "message": {
                        "tool_calls": [
                            {
                                "id": "call_1",
                                "function": {
                                    "name": "get_config",
                                    "arguments": {}
                                }
                            }
                        ]
                    }
                },
                {
                    "message": {
                        "content": "Here is the config you requested."
                    }
                }
            ]

            await ask.CmdletAsk(client, triggerMessage, [])

            # Verify ollama.chat was called twice
            self.assertEqual(mock_chat.call_count, 2)
            # Verify triggerMessage.reply was called with the final response
            triggerMessage.reply.assert_called_with("Here is the config you requested.")

            # Regression: the model's own assistant tool-call message must be
            # part of the context for the second call, otherwise it re-issues
            # the same tool call forever.
            second_call_messages = mock_chat.call_args_list[1][1]["messages"]
            assistant_tool_msgs = [
                m for m in second_call_messages
                if m.get("role") == "assistant" and m.get("tool_calls")
            ]
            self.assertTrue(assistant_tool_msgs)
            self.assertEqual(assistant_tool_msgs[0]["tool_calls"][0]["function"]["name"], "get_config")

    async def test_execute_command(self):
        # Mock client
        client = MagicMock()
        client.dict = {
            "ask": {
                "defaultPrompt": "You are a helpful assistant."
            },
            "definitions": {"help": "help description"}
        }
        client.config = {"some": "config"}

        # Mock triggerMessage
        triggerMessage = MagicMock()
        triggerMessage.content = "!alice run command"
        triggerMessage.author.display_name = "TestUser"
        
        async def mock_history(limit):
            yield MagicMock(author=MagicMock(bot=False), content="Previous message", display_name="User1")
            yield MagicMock(author=MagicMock(bot=False), content="Another message", display_name="User2")

        triggerMessage.channel.history = mock_history
        triggerMessage.reply = AsyncMock()

        # Mock execute_command
        with patch('ask.execute_command', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value = "Command executed successfully."

            # Mock ollama.chat
            with patch('ollama.chat') as mock_chat:
                mock_chat.side_effect = [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "id": "call_1",
                                    "function": {
                                        "name": "execute_command",
                                        "arguments": {
                                            "command": "test_cmd",
                                            "args": ["arg1"]
                                        }
                                    }
                                }
                            ]
                        }
                    },
                    {
                        "message": {
                            "content": "Command executed successfully."
                        }
                    }
                ]

                await ask.CmdletAsk(client, triggerMessage, [])

                mock_execute.assert_called_once_with(client, triggerMessage, "test_cmd", ["arg1"])
                triggerMessage.reply.assert_called_with("Command executed successfully.")

    async def test_get_config(self):
        # Mock client
        client = MagicMock()
        client.dict = {
            "ask": {
                "defaultPrompt": "You are a helpful assistant."
            },
            "definitions": {"help": "help description"}
        }
        client.config = {"some": "config"}

        # Mock triggerMessage
        triggerMessage = MagicMock()
        triggerMessage.content = "!alice get config"
        triggerMessage.author.display_name = "TestUser"
        
        async def mock_history(limit):
            yield MagicMock(author=MagicMock(bot=False), content="Previous message", display_name="User1")
            yield MagicMock(author=MagicMock(bot=False), content="Another message", display_name="User2")

        triggerMessage.channel.history = mock_history
        triggerMessage.reply = AsyncMock()

        # Mock ollama.chat
        with patch('ollama.chat') as mock_chat:
            mock_chat.side_effect = [
                {
                    "message": {
                        "tool_calls": [
                            {
                                "id": "call_1",
                                "function": {
                                    "name": "get_config",
                                    "arguments": {}
                                }
                            }
                        ]
                    }
                },
                {
                    "message": {
                        "content": "Config: {'some': 'config'}"
                    }
                }
            ]

            await ask.CmdletAsk(client, triggerMessage, [])

            self.assertEqual(mock_chat.call_count, 2)
            triggerMessage.reply.assert_called_with("Config: {'some': 'config'}")

    async def test_get_definitions(self):
        # Mock client
        client = MagicMock()
        client.dict = {
            "ask": {
                "defaultPrompt": "You are a helpful assistant."
            },
            "definitions": {"help": "help description"}
        }
        client.config = {"some": "config"}

        # Mock triggerMessage
        triggerMessage = MagicMock()
        triggerMessage.content = "!alice get definitions"
        triggerMessage.author.display_name = "TestUser"
        
        async def mock_history(limit):
            yield MagicMock(author=MagicMock(bot=False), content="Previous message", display_name="User1")
            yield MagicMock(author=MagicMock(bot=False), content="Another message", display_name="User2")

        triggerMessage.channel.history = mock_history
        triggerMessage.reply = AsyncMock()

        # Mock ollama.chat
        with patch('ollama.chat') as mock_chat:
            mock_chat.side_effect = [
                {
                    "message": {
                        "tool_calls": [
                            {
                                "id": "call_1",
                                "function": {
                                    "name": "get_definitions",
                                    "arguments": {}
                                }
                            }
                        ]
                    }
                },
                {
                    "message": {
                        "content": "Definitions: {'help': 'help description'}"
                    }
                }
            ]

            await ask.CmdletAsk(client, triggerMessage, [])

            self.assertEqual(mock_chat.call_count, 2)
            triggerMessage.reply.assert_called_with("Definitions: {'help': 'help description'}")

    async def test_cmdlet_ask_pydantic_response(self):
        # The installed ollama client returns pydantic-style objects, not
        # dicts. Simulate that with a stub exposing model_dump().
        class StubResponse:
            def __init__(self, data):
                self._data = data

            def model_dump(self):
                return self._data

        client = MagicMock()
        client.dict = {
            "ask": {
                "defaultPrompt": "You are a helpful assistant."
            },
            "definitions": {"help": "help description"}
        }
        client.config = {"some": "config"}

        triggerMessage = MagicMock()
        triggerMessage.content = "!alice help me"
        triggerMessage.author.display_name = "TestUser"

        async def mock_history(limit):
            yield MagicMock(author=MagicMock(bot=False), content="Previous message", display_name="User1")

        triggerMessage.channel.history = mock_history
        triggerMessage.reply = AsyncMock()

        with patch('ollama.chat') as mock_chat:
            mock_chat.side_effect = [
                StubResponse({
                    "message": {
                        "tool_calls": [
                            {
                                "function": {
                                    "name": "get_config",
                                    "arguments": {}
                                }
                            }
                        ]
                    }
                }),
                StubResponse({
                    "message": {
                        "content": "Here is the config you requested."
                    }
                })
            ]

            await ask.CmdletAsk(client, triggerMessage, [])

            self.assertEqual(mock_chat.call_count, 2)
            triggerMessage.reply.assert_called_with("Here is the config you requested.")

    async def test_cmdlet_ask_string_arguments(self):
        # Some models return tool arguments as a JSON string instead of a
        # dict; the loop must parse them before dispatching.
        client = MagicMock()
        client.dict = {
            "ask": {
                "defaultPrompt": "You are a helpful assistant."
            },
            "definitions": {"help": "help description"}
        }
        client.config = {"some": "config"}

        triggerMessage = MagicMock()
        triggerMessage.content = "!alice run command"
        triggerMessage.author.display_name = "TestUser"

        async def mock_history(limit):
            yield MagicMock(author=MagicMock(bot=False), content="Previous message", display_name="User1")

        triggerMessage.channel.history = mock_history
        triggerMessage.reply = AsyncMock()

        with patch('ask.execute_command', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value = "Command executed successfully."

            with patch('ollama.chat') as mock_chat:
                mock_chat.side_effect = [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": "execute_command",
                                        "arguments": '{"command": "help", "args": ["default"]}'
                                    }
                                }
                            ]
                        }
                    },
                    {
                        "message": {
                            "content": "Command executed successfully."
                        }
                    }
                ]

                await ask.CmdletAsk(client, triggerMessage, [])

                mock_execute.assert_called_once_with(client, triggerMessage, "help", ["default"])
                triggerMessage.reply.assert_called_with("Command executed successfully.")

    async def test_execute_command_uses_running_module(self):
        # Production scenario: the bot is started with `python Alice.py`, so
        # the module lives as __main__ and "Alice" is NOT in sys.modules.
        # execute_command must reuse the running module instead of
        # re-importing (which re-executes client.run -> asyncio.run error).
        import sys
        import types

        fake_alice = types.ModuleType("fake_alice_main")
        calls = []

        async def fake_parse(client, message):
            calls.append((client, message))

        fake_alice.CommandParseAndExecute = fake_parse

        old_main = sys.modules.get("__main__")
        old_alice = sys.modules.pop("Alice", None)
        sys.modules["__main__"] = fake_alice
        try:
            client = MagicMock()
            triggerMessage = MagicMock()
            result = await ask.execute_command(client, triggerMessage, "info", [])
        finally:
            sys.modules["__main__"] = old_main
            if old_alice is not None:
                sys.modules["Alice"] = old_alice

        self.assertIn("Command 'info' executed", result)
        self.assertEqual(len(calls), 1)
        self.assertTrue(calls[0][1].content.startswith("!alice info"))

    async def test_execute_command_real_guild_sets_nickname(self):
        # Regression: with plain MagicMock stand-ins the fake message's
        # guild.me.edit raised 'MagicMock object can't be awaited' inside
        # CmdletNickname, the failure went to a discarded AsyncMock reply,
        # and execute_command still claimed success. The fake message must
        # carry the real guild and author so guild.me.edit hits the real
        # bot Member and the nick actually changes.
        author = MagicMock()
        author.name = "tenshukun"

        bot_member = MagicMock()
        bot_member.display_name = "lurking_sleepily"
        bot_member.edit = AsyncMock()
        bot_member.guild_permissions.manage_nicknames = True

        guild = MagicMock()
        guild.me = bot_member

        triggerMessage = MagicMock()
        triggerMessage.author = author
        triggerMessage.guild = guild

        client = MagicMock()
        result = await ask.execute_command(client, triggerMessage, "nickname", ["set", "Alice"])

        bot_member.edit.assert_awaited_once_with(nick="Alice")
        self.assertIn("executed successfully", result)
        self.assertIn("successfully set to Alice", result)

    async def test_execute_command_failure_propagates(self):
        # If the underlying action fails, the tool result handed to the
        # model must say so, instead of blanket success.
        author = MagicMock()
        author.name = "tenshukun"

        bot_member = MagicMock()
        bot_member.display_name = "lurking_sleepily"
        bot_member.edit = AsyncMock(side_effect=Exception("boom"))
        bot_member.guild_permissions.manage_nicknames = True

        guild = MagicMock()
        guild.me = bot_member

        triggerMessage = MagicMock()
        triggerMessage.author = author
        triggerMessage.guild = guild

        client = MagicMock()
        result = await ask.execute_command(client, triggerMessage, "nickname", ["set", "Alice"])

        self.assertIn("Failed to set nickname: boom", result)
        self.assertNotIn("executed successfully", result)

    async def test_execute_command_unauthorized_propagates(self):
        # The real triggering author is carried into the fake message, so
        # the cmdlet's security check runs against the human who asked.
        author = MagicMock()
        author.name = "someone_else"
        author.guild_permissions.administrator = False
        author.guild_permissions.manage_nicknames = False

        guild = MagicMock()
        guild.me = MagicMock()

        triggerMessage = MagicMock()
        triggerMessage.author = author
        triggerMessage.guild = guild

        client = MagicMock()
        result = await ask.execute_command(client, triggerMessage, "nickname", ["set", "Alice"])

        self.assertIn("Error 105", result)
        self.assertIn("Insufficient Authority", result)
        self.assertNotIn("executed successfully", result)

    # --- Ask -> increment feature control ---

    INCR_GUILD_ID = 1334237997834440807

    def _increment_client(self, enabled=False):
        # A client shaped for the real Increment cmdlet: a real
        # incrementSettings dict (so on/off/channel assertions are
        # meaningful), the reply-string definitions it looks up, and an
        # incrementFunction task that exits immediately (boom history)
        # instead of looping forever in the test loop.
        client = MagicMock()
        client.incrementSettings = {
            self.INCR_GUILD_ID: {"enabled": enabled, "maximum": 100, "channel": 1582499911465832499}
        }
        client.dict = {
            "increment": {
                "setOnSucseed": "Counting subsystem is now active.",
                "setOffSucseed": "Counting subsystem is now inactive.",
                "setOnAlready": "Counting subsystem was already active.",
                "setOffAlready": "Counting subsystem was already inactive.",
            }
        }
        client.wait_until_ready = AsyncMock()

        async def boom_history(limit):
            raise RuntimeError("test: end the increment task")
            yield  # pragma: no cover

        client.get_channel = MagicMock(return_value=MagicMock(history=boom_history))
        return client

    def _increment_trigger(self):
        triggerMessage = MagicMock()
        triggerMessage.guild = MagicMock(id=self.INCR_GUILD_ID)
        triggerMessage.author = MagicMock(name="tenshukun")
        return triggerMessage

    def _fake_increment_asyncio(self):
        # Real asyncio, but sleep is instant: the spawned increment task
        # must not hold a real 6s sleep in the test loop.
        fake = MagicMock(wraps=asyncio)
        fake.sleep = AsyncMock()
        return fake

    async def test_execute_command_increment_on(self):
        # "turn the counter on" must land on the real Increment cmdlet and
        # actually flip the guild's enabled flag.
        client = self._increment_client(enabled=False)
        with patch.object(Increment, "asyncio", self._fake_increment_asyncio()):
            result = await ask.execute_command(client, self._increment_trigger(), "increment", ["on"])
        self.assertTrue(client.incrementSettings[self.INCR_GUILD_ID]["enabled"])
        self.assertIn("executed successfully", result)
        self.assertIn("now active", result)

    async def test_execute_command_increment_off(self):
        client = self._increment_client(enabled=True)
        result = await ask.execute_command(client, self._increment_trigger(), "increment", ["off"])
        self.assertFalse(client.incrementSettings[self.INCR_GUILD_ID]["enabled"])
        self.assertIn("executed successfully", result)
        self.assertIn("now inactive", result)

    async def test_execute_command_increment_channel_status(self):
        client = self._increment_client(enabled=True)
        result = await ask.execute_command(client, self._increment_trigger(), "increment", ["channel"])
        self.assertIn("Current counting channel is <#1582499911465832499", result)
        self.assertIn("executed successfully", result)

    async def test_execute_command_increment_channel_set(self):
        # channel_set retargets the subsystem and restarts it.
        client = self._increment_client(enabled=True)
        with patch.object(Increment, "asyncio", self._fake_increment_asyncio()):
            result = await ask.execute_command(client, self._increment_trigger(), "increment", ["channel_set", "999999999999999999"])
        self.assertEqual(client.incrementSettings[self.INCR_GUILD_ID]["channel"], 999999999999999999)
        self.assertTrue(client.incrementSettings[self.INCR_GUILD_ID]["enabled"])
        self.assertIn("executed successfully", result)
        self.assertIn("successfully set to <#999999999999999999>", result)

    async def test_list_channels(self):
        triggerMessage = MagicMock()
        general = MagicMock()
        general.name = "general"
        general.id = 111111111111111111
        counting = MagicMock()
        counting.name = "counting"
        counting.id = 222222222222222222
        triggerMessage.guild.text_channels = [general, counting]

        filtered = await ask.list_channels(triggerMessage, "count")
        self.assertIn("counting", filtered)
        self.assertNotIn("general", filtered)

        all_channels = await ask.list_channels(triggerMessage)
        self.assertIn("general", all_channels)
        self.assertIn("counting", all_channels)

        no_guild = MagicMock(spec=[])
        result = await ask.list_channels(no_guild, "count")
        self.assertIn("No server context", result)

    async def test_loop_dispatches_list_channels(self):
        # New dispatch branch: the model's list_channels call must return
        # the matching channel id (and only the match) as its tool result.
        client = MagicMock()
        client.dict = {"ask": {"defaultPrompt": "You are a helpful assistant."}}
        client.config = {"some": "config"}

        triggerMessage = MagicMock()
        triggerMessage.content = "!alice ask which channel is counting in"
        triggerMessage.author.display_name = "Sales"
        triggerMessage.author.id = 987654321098765432

        general = MagicMock()
        general.name = "general"
        general.id = 111111111111111111
        counting = MagicMock()
        counting.name = "counting"
        counting.id = 222222222222222222
        triggerMessage.guild.text_channels = [general, counting]

        async def mock_history(limit):
            yield MagicMock(author=MagicMock(bot=False, id=333333333333333333, display_name="User1"), content="hi")

        triggerMessage.channel.history = mock_history
        triggerMessage.reply = AsyncMock()

        with patch('ollama.chat') as mock_chat:
            mock_chat.side_effect = [
                {"message": {"content": None, "tool_calls": [
                    {"function": {"name": "list_channels",
                                 "arguments": '{"query": "count"}'}}
                ]}},
                {"message": {"content": "The counting channel is <#222222222222222222>."}},
            ]
            await ask.CmdletAsk(client, triggerMessage, [])

        second_call_messages = mock_chat.call_args_list[1][1]["messages"]
        tool_results = [m for m in second_call_messages if m.get("role") == "tool"]
        self.assertTrue(tool_results)
        joined = " ".join(m.get("content", "") for m in tool_results)
        self.assertIn("222222222222222222", joined)
        self.assertNotIn("111111111111111111", joined)
        triggerMessage.reply.assert_awaited_once()

    async def test_history_filters_own_errors_by_self_id(self):
        # In some channels message.author.bot is False even for the bot's
        # own messages, so ownership must be detectable via client.user.id.
        client = MagicMock()
        client.user.id = 111111111111111111
        client.dict = {
            "ask": {"defaultPrompt": "You are a helpful assistant."},
            "definitions": {"help": "help description"}
        }
        client.config = {"some": "config"}

        triggerMessage = MagicMock()
        triggerMessage.content = "!alice what did you say?"
        triggerMessage.author.display_name = "TestUser"

        bot_author = MagicMock(bot=False, id=111111111111111111, display_name="Alice")
        human_author = MagicMock(bot=False, id=222222222222222222, display_name="User1")

        async def mock_history(limit):
            yield MagicMock(author=bot_author, content="Error 102: Unknown Command input.")
            yield MagicMock(author=bot_author, content="I am Alice.")
            yield MagicMock(author=human_author, content="hello")

        triggerMessage.channel.history = mock_history
        triggerMessage.reply = AsyncMock()

        with patch('ollama.chat') as mock_chat:
            mock_chat.return_value = {"message": {"content": "ok"}}
            await ask.CmdletAsk(client, triggerMessage, [])

        sent_messages = mock_chat.call_args_list[0][1]["messages"]
        contents = [m["content"] for m in sent_messages]
        self.assertNotIn("Alice: Error 102: Unknown Command input.", contents)
        self.assertIn("Alice: I am Alice.", contents)
        self.assertIn("User1: hello", contents)
        # The bot's own message must be tagged as assistant, not user
        bot_entry = [m for m in sent_messages if m["content"] == "Alice: I am Alice."][0]
        self.assertEqual(bot_entry["role"], "assistant")
        # The user IDs must still reach the model — via the system-prompt
        # roster, not inline in the message labels (which the model would
        # imitate into its replies).
        system_content = sent_messages[0]["content"]
        self.assertIn("111111111111111111", system_content)
        self.assertIn("222222222222222222", system_content)

    async def test_requester_identity_in_system_prompt(self):
        # The triggering user's ID must reach the model's context, so
        # self-referential requests ("make my nickname X") can be executed
        # against <@id> targets instead of the bot asking for its user's ID.
        client = MagicMock()
        client.dict = {
            "ask": {"defaultPrompt": "You are a helpful assistant."},
            "definitions": {"help": "help description"}
        }
        client.config = {"some": "config"}

        triggerMessage = MagicMock()
        triggerMessage.content = "!alice ask make my nickname alice"
        triggerMessage.author.name = "sales"
        triggerMessage.author.display_name = "Sales"
        triggerMessage.author.id = 987654321098765432

        async def mock_history(limit):
            yield MagicMock(author=MagicMock(bot=False), content="hello", display_name="Sales")

        triggerMessage.channel.history = mock_history
        triggerMessage.reply = AsyncMock()

        with patch('ollama.chat') as mock_chat:
            mock_chat.return_value = {"message": {"content": "ok"}}
            await ask.CmdletAsk(client, triggerMessage, [])

        sent_messages = mock_chat.call_args_list[0][1]["messages"]
        system_content = sent_messages[0]["content"]
        self.assertIn("987654321098765432", system_content)
        self.assertIn("Sales", system_content)

    def test_strip_history_label_prefix(self):
        # Plain and @-prefixed labels are stripped, including doubled ones.
        self.assertEqual(
            ask.strip_history_label_prefix("Alice (id: 111111111111111111): My nickname has been set to Alice."),
            "My nickname has been set to Alice.",
        )
        self.assertEqual(
            ask.strip_history_label_prefix("@Alice (id: 697997666033991691): hello there"),
            "hello there",
        )
        self.assertEqual(
            ask.strip_history_label_prefix("Sales (id: 42): Sales (id: 42): done"),
            "done",
        )
        # A reply that is only the label must not become an empty string.
        self.assertEqual(
            ask.strip_history_label_prefix("Alice (id: 42): "),
            "Alice (id: 42): ",
        )
        # Normal replies pass through untouched.
        self.assertEqual(ask.strip_history_label_prefix("hello, no label here"), "hello, no label here")
        self.assertEqual(ask.strip_history_label_prefix("Note (ids: 12): not a label"), "Note (ids: 12): not a label")

    async def test_reply_strips_copied_history_label(self):
        # Regression: the model copied the "Name (id: ...): " history label
        # into its own reply ("Alice (id: 697...): My nickname has been set
        # to Alice."). The label must be stripped before the reply is sent.
        client = MagicMock()
        client.dict = {
            "ask": {"defaultPrompt": "You are a helpful assistant."},
            "definitions": {"help": "help description"}
        }
        client.config = {"some": "config"}

        triggerMessage = MagicMock()
        triggerMessage.content = "!alice ask set your nickname to Alice"
        triggerMessage.author.display_name = "Sales"
        triggerMessage.author.id = 987654321098765432

        async def mock_history(limit):
            yield MagicMock(author=MagicMock(bot=False, id=111111111111111111, display_name="Alice"), content="I am Alice.")

        triggerMessage.channel.history = mock_history
        triggerMessage.reply = AsyncMock()

        with patch('ollama.chat') as mock_chat:
            mock_chat.return_value = {
                "message": {"content": "Alice (id: 697997666033991691): My nickname has been set to Alice."}
            }
            await ask.CmdletAsk(client, triggerMessage, [])

        triggerMessage.reply.assert_awaited_once()
        sent = triggerMessage.reply.await_args_list[0][0][0]
        self.assertEqual(sent, "My nickname has been set to Alice.")
        self.assertNotIn("id:", sent)

    async def test_send_message_strips_copied_history_label(self):
        # The send_message tool path sends straight to the channel too, so
        # its content gets the same label stripping.
        client = MagicMock()
        client.dict = {
            "ask": {"defaultPrompt": "You are a helpful assistant."},
            "definitions": {"help": "help description"}
        }
        client.config = {"some": "config"}

        triggerMessage = MagicMock()
        triggerMessage.content = "!alice ask hello"
        triggerMessage.author.display_name = "Sales"
        triggerMessage.author.id = 987654321098765432

        async def mock_history(limit):
            yield MagicMock(author=MagicMock(bot=False, id=222222222222222222, display_name="User1"), content="hi")

        triggerMessage.channel.history = mock_history
        triggerMessage.reply = AsyncMock()

        with patch('ollama.chat') as mock_chat:
            mock_chat.side_effect = [
                {"message": {"content": None, "tool_calls": [
                    {"function": {"name": "send_message",
                                 "arguments": '{"content": "User1 (id: 222222222222222222): hi User1"}'}}
                ]}},
                {"message": {"content": "done"}},
            ]
            await ask.CmdletAsk(client, triggerMessage, [])

        sent_contents = [c.await_args_list[0][0][0] for c in [triggerMessage.reply]]
        self.assertIn("hi User1", sent_contents)
        self.assertNotIn("User1 (id:", sent_contents)

    async def test_final_reply_duplicate_of_send_message_is_suppressed(self):
        # Regression (3:21 PM production): the model delivered its answer
        # with the send_message tool AND repeated the same text as its
        # final content ("The response is already sent. Let me just
        # provide my final answer."), so the same message was posted twice.
        # The final content must be suppressed when it repeats the text
        # already sent via the tool.
        answer = ("For the record: I am not a made-up girlfriend. I am a machine operator. "
                  "I process inputs, execute commands, and return outputs.")
        client = MagicMock()
        client.dict = {
            "ask": {"defaultPrompt": "You are a helpful assistant."},
            "definitions": {"help": "help description"}
        }
        client.config = {"some": "config"}

        triggerMessage = MagicMock()
        triggerMessage.content = "!alice ask refute that claim"
        triggerMessage.author.display_name = "Name"
        triggerMessage.author.id = 987654321098765432

        async def mock_history(limit):
            yield MagicMock(author=MagicMock(bot=False, id=222222222222222222, display_name="User1"), content="ur made up gf?")

        triggerMessage.channel.history = mock_history
        triggerMessage.reply = AsyncMock()

        with patch('ollama.chat') as mock_chat:
            mock_chat.side_effect = [
                {"message": {"content": None, "tool_calls": [
                    {"function": {"name": "send_message",
                                 "arguments": '{"content": "%s"}' % answer}}
                ]}},
                # Same text again, as the "final answer" (word for word,
                # plus a glued-on tail - both must be caught).
                {"message": {"content": answer + " That said, good night to all of you."}},
            ]
            await ask.CmdletAsk(client, triggerMessage, [])

        # Exactly ONE message reached the channel: the send_message one.
        triggerMessage.reply.assert_awaited_once()
        self.assertEqual(triggerMessage.reply.await_args_list[0][0][0], answer)

    async def test_final_reply_different_after_send_message_still_sends(self):
        # Guard against over-suppression: a genuinely different final
        # answer (a real summary after an interim note) must still post.
        client = MagicMock()
        client.dict = {
            "ask": {"defaultPrompt": "You are a helpful assistant."},
            "definitions": {"help": "help description"}
        }
        client.config = {"some": "config"}

        triggerMessage = MagicMock()
        triggerMessage.content = "!alice ask is the counter on"
        triggerMessage.author.display_name = "Name"
        triggerMessage.author.id = 987654321098765432

        async def mock_history(limit):
            yield MagicMock(author=MagicMock(bot=False, id=222222222222222222, display_name="User1"), content="is the counter on?")

        triggerMessage.channel.history = mock_history
        triggerMessage.reply = AsyncMock()

        with patch('ollama.chat') as mock_chat:
            mock_chat.side_effect = [
                {"message": {"content": None, "tool_calls": [
                    {"function": {"name": "send_message",
                                 "arguments": '{"content": "One moment, checking..."}'}}
                ]}},
                {"message": {"content": "The counting subsystem is active on #counting."}},
            ]
            await ask.CmdletAsk(client, triggerMessage, [])

        self.assertEqual(triggerMessage.reply.await_count, 2)
        self.assertEqual(triggerMessage.reply.await_args_list[0][0][0], "One moment, checking...")
        self.assertEqual(triggerMessage.reply.await_args_list[1][0][0], "The counting subsystem is active on #counting.")

    def test_is_duplicate_of_normalization(self):
        sent = ["For the record: I am not a made-up girlfriend. I am a machine operator."]
        # Exact, case/space-insensitive, and with extra tail or head.
        self.assertTrue(ask._is_duplicate_of(sent[0], sent))
        self.assertTrue(ask._is_duplicate_of("  for the RECORD:   i am not a made-up girlfriend. I am a machine operator.  ", sent))
        self.assertTrue(ask._is_duplicate_of(sent[0] + " Good night.", sent))
        self.assertTrue(ask._is_duplicate_of("Quick note: " + sent[0], sent))
        # Unrelated text is not a duplicate.
        self.assertFalse(ask._is_duplicate_of("The counter is on.", sent))
        self.assertFalse(ask._is_duplicate_of("", sent))
        self.assertFalse(ask._is_duplicate_of("anything", []))

    async def test_search_channel_messages(self):
        triggerMessage = MagicMock()

        async def mock_history(limit):
            yield MagicMock(author=MagicMock(display_name="User1"), content="hello world", timestamp="2026-01-01")
            yield MagicMock(author=MagicMock(display_name="User2"), content="goodbye", timestamp="2026-01-02")

        triggerMessage.channel.history = mock_history

        result = await ask.search_channel_messages(triggerMessage, "HELLO", 50)
        self.assertIn("hello world", result)
        self.assertNotIn("goodbye", result)

        self.assertEqual(await ask.search_channel_messages(triggerMessage, "   "), "Search query was empty.")

    async def test_find_user(self):
        triggerMessage = MagicMock()

        sales = MagicMock()
        sales.id = 111111111111111111
        sales.name = "sales"
        sales.display_name = "Sales"
        sales.nickname = None

        lurker = MagicMock()
        lurker.id = 222222222222222222
        lurker.name = "lurking"
        lurker.display_name = "lurking_dragon"
        lurker.nickname = None

        zed = MagicMock()
        zed.id = 333333333333333333
        zed.name = "zzz"
        zed.display_name = "Zed"
        zed.nickname = None

        triggerMessage.guild.members = [sales, lurker, zed]

        # Case-insensitive partial match on name/display_name; non-matches
        # are excluded.
        result = await ask.find_user(triggerMessage, "LURK")
        self.assertIn("222222222222222222", result)
        self.assertIn("lurking_dragon", result)
        self.assertNotIn("111111111111111111", result)
        self.assertNotIn("333333333333333333", result)

        # Matches nicknames too (nickname-only match).
        lurker.nickname = "wyrm"
        self.assertIn("222222222222222222", await ask.find_user(triggerMessage, "wyrm"))

        # Empty query and no-match guards.
        self.assertEqual(await ask.find_user(triggerMessage, "   "), "Search query was empty.")
        self.assertIn("No members matching", await ask.find_user(triggerMessage, "qqqqq"))

        # Limit is respected.
        limited = await ask.find_user(triggerMessage, "l", limit=1)
        self.assertIn("111111111111111111", limited)
        self.assertNotIn("222222222222222222", limited)

        # DM guard: no guild, no member list.
        dm = MagicMock()
        dm.guild = None
        self.assertIn("No server context", await ask.find_user(dm, "sales"))

    async def test_cmdlet_nickname_set_self(self):
        client = MagicMock()
        triggerMessage = MagicMock()
        triggerMessage.author.name = "tenshukun"
        triggerMessage.author.guild_permissions = MagicMock()
        triggerMessage.author.guild_permissions.administrator = True
        triggerMessage.author.guild_permissions.manage_nicknames = True
        
        triggerMessage.guild.me = MagicMock()
        triggerMessage.guild.me.display_name = "Alice"
        triggerMessage.guild.me.edit = AsyncMock()
        
        triggerMessage.channel.history = AsyncMock()
        triggerMessage.reply = AsyncMock()
        
        # !alice nickname set NewNick
        args = ["set", "NewNick"]
        await Alice.CmdletNickname(client, triggerMessage, args)

        
        triggerMessage.guild.me.edit.assert_called_once_with(nick="NewNick")
        triggerMessage.reply.assert_called_with("Nickname for Alice successfully set to NewNick.")

    async def test_cmdlet_nickname_set_self_without_manage_nicknames(self):
        # Regression: the bot must be able to rename ITSELF even without
        # MANAGE_NICKNAMES — Discord allows any member to change their own
        # server nickname, and a blanket permission check here used to
        # block `!alice nickname set Alice` on servers where the bot lacks
        # the role (old build worked, new build refused).
        client = MagicMock()
        triggerMessage = MagicMock()
        triggerMessage.author.name = "tenshukun"

        me = MagicMock()
        me.display_name = "lurking_sleepily"
        me.edit = AsyncMock()
        me.guild_permissions.manage_nicknames = False
        triggerMessage.guild.me = me
        triggerMessage.reply = AsyncMock()

        await Alice.CmdletNickname(client, triggerMessage, ["set", "Alice"])

        me.edit.assert_awaited_once_with(nick="Alice")
        triggerMessage.reply.assert_called_with("Nickname for lurking_sleepily successfully set to Alice.")

    async def test_cmdlet_nickname_set_user_without_manage_nicknames(self):
        # Changing another member's nickname still requires the bot to have
        # MANAGE_NICKNAMES.
        client = MagicMock()
        triggerMessage = MagicMock()
        triggerMessage.author.name = "tenshukun"

        me = MagicMock()
        me.edit = AsyncMock()
        me.guild_permissions.manage_nicknames = False
        triggerMessage.guild.me = me

        other = MagicMock()
        other.display_name = "User1"
        other.edit = AsyncMock()
        triggerMessage.guild.get_member.return_value = other
        triggerMessage.reply = AsyncMock()

        await Alice.CmdletNickname(client, triggerMessage, ["set", "<@123>", "NewNick"])

        other.edit.assert_not_awaited()
        triggerMessage.reply.assert_called_with("I do not have permission to manage nicknames in this server.")

    async def test_cmdlet_nickname_set_user(self):
        client = MagicMock()
        triggerMessage = MagicMock()
        triggerMessage.author.name = "tenshukun"
        triggerMessage.author.guild_permissions = MagicMock()
        triggerMessage.author.guild_permissions.administrator = True
        triggerMessage.author.guild_permissions.manage_nicknames = True
        
        triggerMessage.guild.me = MagicMock()
        
        mock_member = MagicMock()
        mock_member.display_name = "User1"
        mock_member.edit = AsyncMock()
        triggerMessage.guild.get_member.return_value = mock_member
        
        triggerMessage.channel.history = AsyncMock()
        triggerMessage.reply = AsyncMock()
        
        # !alice nickname set <@123> NewNick
        args = ["set", "<@123>", "NewNick"]
        await Alice.CmdletNickname(client, triggerMessage, args)
        
        triggerMessage.guild.get_member.assert_called_once_with(123)
        mock_member.edit.assert_called_once_with(nick="NewNick")
        triggerMessage.reply.assert_called_with("Nickname for User1 successfully set to NewNick.")

    async def test_cmdlet_nickname_set_user_bare_id(self):
        # Regression: the agentic loop hands the target over as a bare
        # numeric user ID ("set", "986831985311887420", "Nales"). Before
        # the fix this fell into the "defaults to Alice" branch — Alice
        # renamed herself to the ID string and the real nickname was
        # silently dropped.
        client = MagicMock()
        triggerMessage = MagicMock()
        triggerMessage.author.name = "tenshukun"

        me = MagicMock()
        me.id = 111111111111111111
        me.display_name = "Alice"
        me.edit = AsyncMock()
        me.guild_permissions.manage_nicknames = True
        triggerMessage.guild.me = me

        saies = MagicMock()
        saies.id = 986831985311887420
        saies.display_name = "Saies"
        saies.edit = AsyncMock()
        triggerMessage.guild.get_member.return_value = saies
        triggerMessage.reply = AsyncMock()

        await Alice.CmdletNickname(client, triggerMessage, ["set", "986831985311887420", "Nales"])

        triggerMessage.guild.get_member.assert_called_once_with(986831985311887420)
        saies.edit.assert_awaited_once_with(nick="Nales")
        me.edit.assert_not_awaited()
        triggerMessage.reply.assert_called_with("Nickname for Saies successfully set to Nales.")

    async def test_cmdlet_nickname_remove_self(self):
        client = MagicMock()
        triggerMessage = MagicMock()
        triggerMessage.author.name = "tenshukun"
        triggerMessage.author.guild_permissions = MagicMock()
        triggerMessage.author.guild_permissions.administrator = True
        triggerMessage.author.guild_permissions.manage_nicknames = True
        
        triggerMessage.guild.me = MagicMock()
        triggerMessage.guild.me.display_name = "Alice"
        triggerMessage.guild.me.edit = AsyncMock()
        
        triggerMessage.channel.history = AsyncMock()
        triggerMessage.reply = AsyncMock()
        
        # !alice nickname remove
        args = ["remove"]
        await Alice.CmdletNickname(client, triggerMessage, args)
        
        triggerMessage.guild.me.edit.assert_called_once_with(nick=None)
        triggerMessage.reply.assert_called_with("Nickname for Alice removed.")

    async def test_cmdlet_nickname_remove_user(self):
        client = MagicMock()
        triggerMessage = MagicMock()
        triggerMessage.author.name = "tenshukun"
        triggerMessage.author.guild_permissions = MagicMock()
        triggerMessage.author.guild_permissions.administrator = True
        triggerMessage.author.guild_permissions.manage_nicknames = True
        
        triggerMessage.guild.me = MagicMock()
        
        mock_member = MagicMock()
        mock_member.display_name = "User1"
        mock_member.edit = AsyncMock()
        triggerMessage.guild.get_member.return_value = mock_member
        
        triggerMessage.channel.history = AsyncMock()
        triggerMessage.reply = AsyncMock()
        
        # !alice nickname remove <@123>
        args = ["remove", "<@123>"]
        await Alice.CmdletNickname(client, triggerMessage, args)
        
        triggerMessage.guild.get_member.assert_called_once_with(123)
        mock_member.edit.assert_called_once_with(nick=None)
        triggerMessage.reply.assert_called_with("Nickname for User1 removed.")

    async def test_cmdlet_nickname_remove_user_bare_id(self):
        # `remove` takes no nickname, so a bare numeric ID is unambiguously
        # a target user ID (the form the agentic loop hands over).
        client = MagicMock()
        triggerMessage = MagicMock()
        triggerMessage.author.name = "tenshukun"

        me = MagicMock()
        me.id = 111111111111111111
        me.display_name = "Alice"
        me.edit = AsyncMock()
        me.guild_permissions.manage_nicknames = True
        triggerMessage.guild.me = me

        saies = MagicMock()
        saies.id = 986831985311887420
        saies.display_name = "Saies"
        saies.edit = AsyncMock()
        triggerMessage.guild.get_member.return_value = saies
        triggerMessage.reply = AsyncMock()

        await Alice.CmdletNickname(client, triggerMessage, ["remove", "986831985311887420"])

        triggerMessage.guild.get_member.assert_called_once_with(986831985311887420)
        saies.edit.assert_awaited_once_with(nick=None)
        me.edit.assert_not_awaited()
        triggerMessage.reply.assert_called_with("Nickname for Saies removed.")

    async def test_cmdlet_nickname_security_fail(self):
        client = MagicMock()
        triggerMessage = MagicMock()
        triggerMessage.author.name = "NotTenshukun"
        triggerMessage.author.guild_permissions = MagicMock()
        triggerMessage.author.guild_permissions.administrator = False
        triggerMessage.author.guild_permissions.manage_nicknames = False
        
        triggerMessage.channel.history = AsyncMock()
        triggerMessage.reply = AsyncMock()
        
        # Use a mock for coreUtils.CmdletError to check if it's called
        with patch('coreUtils.CmdletError') as mock_error:
            # !alice nickname set NewNick
            args = ["nickname", "set", "NewNick"]
            await Alice.CmdletNickname(client, triggerMessage, args)
            
            mock_error.assert_called_once_with(triggerMessage, [105])

    # ------------------------------------------------------------------
    # Cross-channel tools: send_message 'channel' target +
    # get_channel_messages + list_channels voice inclusion.
    # ------------------------------------------------------------------

    def _make_ask_harness(self, guild_channels=()):
        client = MagicMock()
        client.dict = {
            "ask": {"defaultPrompt": "You are a helpful assistant."},
            "definitions": {"help": "help description"}
        }
        client.config = {"some": "config"}

        triggerMessage = MagicMock()
        triggerMessage.content = "!alice ask hello"
        triggerMessage.author.display_name = "Sales"
        triggerMessage.author.id = 987654321098765432

        guild = MagicMock()
        guild.text_channels = list(guild_channels)
        guild.voice_channels = []
        triggerMessage.guild = guild

        async def mock_history(limit):
            yield MagicMock(author=MagicMock(bot=False, id=222222222222222222, display_name="User1"), content="hi")

        triggerMessage.channel.history = mock_history
        triggerMessage.reply = AsyncMock()
        return client, triggerMessage, guild

    @staticmethod
    def _channel(id_, name, send=None, history=None):
        # Plain object with real attributes - MagicMock(name=...) is a
        # reserved ctor arg and does NOT set a .name attribute.
        ch = type("Channel", (), {"id": id_, "name": name})()
        if send is not None:
            ch.send = send
        if history is not None:
            ch.history = history
        return ch

    async def test_send_message_to_other_channel_by_id(self):
        # send_message with a channel ID goes to that channel, not the
        # current one.
        text_channel = self._channel(111222333444555666, "counting", send=AsyncMock())
        client, triggerMessage, guild = self._make_ask_harness([text_channel])

        with patch('ollama.chat') as mock_chat:
            mock_chat.side_effect = [
                {"message": {"content": None, "tool_calls": [
                    {"function": {"name": "send_message",
                                 "arguments": '{"content": "heads up", "channel": "111222333444555666"}'}}
                ]}},
                {"message": {"content": "done"}},
            ]
            await ask.CmdletAsk(client, triggerMessage, [])

        text_channel.send.assert_awaited_once_with("heads up")
        # The final confirmation still goes to the current channel.
        self.assertEqual(triggerMessage.reply.await_count, 1)
        self.assertEqual(triggerMessage.reply.await_args_list[0][0][0], "done")

    async def test_send_message_to_channel_by_name(self):
        # A channel name resolves just like an ID (exact name match).
        text_channel = self._channel(111222333444555666, "counting", send=AsyncMock())
        client, triggerMessage, guild = self._make_ask_harness([text_channel])

        with patch('ollama.chat') as mock_chat:
            mock_chat.side_effect = [
                {"message": {"content": None, "tool_calls": [
                    {"function": {"name": "send_message",
                                 "arguments": '{"content": "heads up", "channel": "counting"}'}}
                ]}},
                {"message": {"content": "done"}},
            ]
            await ask.CmdletAsk(client, triggerMessage, [])

        text_channel.send.assert_awaited_once_with("heads up")

    async def test_send_message_to_voice_channel_rejected(self):
        # Voice channels have no .send; the tool must report an error
        # instead of posting anything.
        voice = type("VoiceChannel", (), {"id": 555666777888999000, "name": "General Voice"})()
        client, triggerMessage, guild = self._make_ask_harness()
        guild.voice_channels = [voice]

        with patch('ollama.chat') as mock_chat:
            mock_chat.side_effect = [
                {"message": {"content": None, "tool_calls": [
                    {"function": {"name": "send_message",
                                 "arguments": '{"content": "hello", "channel": "General Voice"}'}}
                ]}},
                {"message": {"content": "sorry, that channel is voice-only"}},
            ]
            await ask.CmdletAsk(client, triggerMessage, [])

        self.assertFalse(hasattr(voice, "send"))
        self.assertEqual(triggerMessage.reply.await_count, 1)
        self.assertEqual(triggerMessage.reply.await_args_list[0][0][0], "sorry, that channel is voice-only")

    async def test_send_message_unknown_channel_replies_to_current(self):
        # An unresolvable channel is an error result; nothing is posted
        # anywhere except the normal final answer.
        text_channel = self._channel(111222333444555666, "counting", send=AsyncMock())
        client, triggerMessage, guild = self._make_ask_harness([text_channel])

        with patch('ollama.chat') as mock_chat:
            mock_chat.side_effect = [
                {"message": {"content": None, "tool_calls": [
                    {"function": {"name": "send_message",
                                 "arguments": '{"content": "hi", "channel": "no-such-channel"}'}}
                ]}},
                {"message": {"content": "I could not find that channel."}},
            ]
            await ask.CmdletAsk(client, triggerMessage, [])

        text_channel.send.assert_not_awaited()
        self.assertEqual(triggerMessage.reply.await_count, 1)
        self.assertEqual(triggerMessage.reply.await_args_list[0][0][0], "I could not find that channel.")

    async def test_list_channels_includes_voice(self):
        text = self._channel(111222333444555666, "counting")
        voice = self._channel(555666777888999000, "General Voice")
        client, triggerMessage, guild = self._make_ask_harness([text])
        guild.voice_channels = [voice]

        out = await ask.list_channels(triggerMessage, "")
        parsed = json.loads(out)
        self.assertEqual(len(parsed), 2)
        by_name = {c["name"]: c for c in parsed}
        self.assertEqual(by_name["counting"]["type"], "text")
        self.assertEqual(by_name["General Voice"]["type"], "voice")
        self.assertEqual(by_name["counting"]["id"], "111222333444555666")

    async def test_get_channel_messages_from_other_channel(self):
        # Pulling recent messages from another channel by ID and by name.
        msgs = [
            MagicMock(author=MagicMock(display_name="User1", name="user1"), content="first"),
            MagicMock(author=MagicMock(display_name="User2", name="user2"), content="second"),
        ]
        async def hist(limit):
            for m in msgs:
                yield m
        other = self._channel(111222333444555666, "counting", history=hist)
        client, triggerMessage, guild = self._make_ask_harness([other])

        by_id = await ask.get_channel_messages(triggerMessage, "111222333444555666", 5)
        self.assertEqual(by_id, "[User1] first\n[User2] second")

        by_name = await ask.get_channel_messages(triggerMessage, "counting", 5)
        self.assertEqual(by_name, "[User1] first\n[User2] second")

        unknown = await ask.get_channel_messages(triggerMessage, "no-such-channel")
        self.assertIn("No channel matching", unknown)

    async def test_get_channel_messages_current_channel_default(self):
        # No 'channel' argument reads the channel the conversation is in.
        async def hist(limit):
            yield MagicMock(author=MagicMock(display_name="User1", name="user1"), content="only")
        current = self._channel(999888777666555444, "here", history=hist)
        client, triggerMessage, guild = self._make_ask_harness()
        triggerMessage.channel = current

        out = await ask.get_channel_messages(triggerMessage, None, 10)
        self.assertEqual(out, "[User1] only")

    def test_resolve_channel_ambiguous_name(self):
        a = self._channel(111111111111111111, "general")
        b = self._channel(222222222222222222, "general-chat")
        client, triggerMessage, guild = self._make_ask_harness([a, b])

        # Exact name resolves unambiguously (exact beats partial).
        resolved, err = ask._resolve_channel(triggerMessage, "general")
        self.assertIsNone(err)
        self.assertEqual(resolved.id, 111111111111111111)

        # A partial that hits only one channel also resolves.
        resolved, err = ask._resolve_channel(triggerMessage, "chat")
        self.assertIsNone(err)
        self.assertEqual(resolved.id, 222222222222222222)

        # A partial that hits both must fail with guidance to use the ID.
        resolved, err = ask._resolve_channel(triggerMessage, "gen")
        self.assertIsNone(resolved)
        self.assertIn("Ambiguous", err)

        # <#id> mention form also resolves.
        resolved, err = ask._resolve_channel(triggerMessage, "<#111111111111111111>")
        self.assertIsNone(err)
        self.assertEqual(resolved.id, 111111111111111111)

        # Unknown channel errors.
        resolved, err = ask._resolve_channel(triggerMessage, "nope")
        self.assertIsNone(resolved)
        self.assertIn("No channel matching", err)

if __name__ == "__main__":
    unittest.main()
