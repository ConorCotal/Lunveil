import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from cogs.VoicePresence import module


class FakeVoiceChannel:
    def __init__(self, guild, channel_id=123):
        self.guild = guild
        self.id = channel_id
        self.connect = AsyncMock()


class VoicePresenceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.guild = SimpleNamespace(voice_client=None)
        self.channel = FakeVoiceChannel(self.guild)
        self.bot = SimpleNamespace(
            user=SimpleNamespace(id=999),
            get_channel=lambda channel_id: self.channel,
            fetch_channel=AsyncMock(),
        )
        self.cog = module.VoicePresence(self.bot)

    async def test_moves_existing_connection_back_to_configured_channel(self):
        voice_client = SimpleNamespace(
            channel=SimpleNamespace(id=456),
            is_connected=lambda: True,
            move_to=AsyncMock(),
        )
        self.guild.voice_client = voice_client

        with (
            patch.object(module.config, "Voice_Channel_ID", 123),
            patch.object(module.discord, "VoiceChannel", FakeVoiceChannel),
        ):
            await self.cog._ensure_connected()

        voice_client.move_to.assert_awaited_once_with(self.channel)
        self.channel.connect.assert_not_awaited()

    async def test_connects_when_not_already_in_voice(self):
        with (
            patch.object(module.config, "Voice_Channel_ID", 123),
            patch.object(module.discord, "VoiceChannel", FakeVoiceChannel),
        ):
            await self.cog._ensure_connected()

        self.channel.connect.assert_awaited_once_with(reconnect=True)

    async def test_reconnects_after_voice_client_disconnects(self):
        voice_client = SimpleNamespace(
            is_connected=lambda: False,
            disconnect=AsyncMock(),
        )
        self.guild.voice_client = voice_client

        with (
            patch.object(module.config, "Voice_Channel_ID", 123),
            patch.object(module.discord, "VoiceChannel", FakeVoiceChannel),
        ):
            await self.cog._ensure_connected()

        voice_client.disconnect.assert_awaited_once_with(force=True)
        self.channel.connect.assert_awaited_once_with(reconnect=True)

    async def test_voice_state_update_defers_reconnection_check(self):
        self.cog._maintain_connection = AsyncMock()

        with patch.object(module, "VOICE_STATE_RECHECK_DELAY", 0.01):
            await self.cog.on_voice_state_update(self.bot.user, None, None)
            await asyncio.sleep(0)
            self.cog._maintain_connection.assert_not_awaited()

            await asyncio.sleep(0.02)

        self.cog._maintain_connection.assert_awaited_once_with()


if __name__ == "__main__":
    unittest.main()
