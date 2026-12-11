import logging
import asyncio

import discord
from discord import app_commands
from discord.ext import commands

from config.Manager import ConfigManager


logger = logging.getLogger("bot.voice")
config = ConfigManager()
VOICE_STATE_RECHECK_DELAY = 10


class VoicePresence(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._connection_lock = asyncio.Lock()
        self._voice_state_task = None

    async def _ensure_connected(self):
        channel_id = config.Voice_Channel_ID
        if channel_id is None:
            raise ValueError("Voice_Channel_ID is not configured")

        channel = self.bot.get_channel(channel_id)
        if channel is None:
            channel = await self.bot.fetch_channel(channel_id)

        if not isinstance(channel, discord.VoiceChannel):
            raise ValueError(f"Configured channel is not a voice channel: {channel_id}")

        async with self._connection_lock:
            voice_client = channel.guild.voice_client
            if voice_client is not None and voice_client.is_connected():
                if voice_client.channel.id != channel.id:
                    await voice_client.move_to(channel)
                return

            if voice_client is not None:
                await voice_client.disconnect(force=True)

            await channel.connect(reconnect=True)

    async def _maintain_connection(self):
        if config.Voice_Channel_ID is None:
            return

        try:
            await self._ensure_connected()
        except (discord.DiscordException, OSError, RuntimeError, ValueError):
            logger.exception(
                "Could not connect to configured voice channel channel_id=%s",
                config.Voice_Channel_ID,
            )

    @commands.Cog.listener()
    async def on_ready(self):
        await self._maintain_connection()

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        if self.bot.user is not None and member.id == self.bot.user.id:
            if self._voice_state_task is not None and not self._voice_state_task.done():
                self._voice_state_task.cancel()
            self._voice_state_task = asyncio.create_task(
                self._recheck_after_voice_state_update()
            )

    async def _recheck_after_voice_state_update(self):
        await asyncio.sleep(VOICE_STATE_RECHECK_DELAY)
        await self._maintain_connection()

    def cog_unload(self):
        if self._voice_state_task is not None:
            self._voice_state_task.cancel()

    @app_commands.command(name="voice", description="Dołącz do stałego kanału głosowego.")
    async def voice(self, interaction: discord.Interaction):
        if config.Voice_Channel_ID is None:
            await interaction.response.send_message(
                "Administrator musi ustawić `Voice_Channel_ID` w `config/config.yml`.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True)
        try:
            await self._ensure_connected()
        except (discord.DiscordException, OSError, RuntimeError, ValueError):
            logger.exception(
                "Voice command failed channel_id=%s user_id=%s",
                config.Voice_Channel_ID,
                interaction.user.id,
            )
            await interaction.followup.send(
                "Nie udało się połączyć z skonfigurowanym kanałem głosowym. "
                "Sprawdź ID kanału oraz uprawnienia bota.",
                ephemeral=True,
            )
            return

        await interaction.followup.send(
            f"Dołączono do <#{config.Voice_Channel_ID}>. "
            "Będę wracać na ten kanał po rozłączeniu lub przeniesieniu.",
            ephemeral=True,
        )


async def setup(bot):
    await bot.add_cog(VoicePresence(bot))
