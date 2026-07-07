import time

import discord
from discord.ext import commands

from core.database.repositories.guild_config import get_guild_config
from core.database.repositories.users import ensure_user, set_voice_joined_at, touch_last_message
from core.systems.leveling import grant_xp
from core.systems.quests import record_chat_activity, record_voice_minutes


async def _announce_completions(channel: discord.abc.Messageable, member: discord.abc.User, completions) -> None:
    for completion in completions:
        text = f"🎯 {member.mention} completed **{completion.quest['title']}**! (+{completion.quest['xpReward']} XP)"
        if completion.xp_grant.leveled_up:
            text += f"\n🎉 {member.mention} leveled up to **level {completion.xp_grant.level}**!"
        try:
            await channel.send(text)
        except discord.DiscordException:
            pass


class ListenersCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        # Pick up members already sitting in voice channels when the bot (re)starts,
        # so their time in voice still counts even though we missed their join event.
        now_ms = int(time.time() * 1000)
        for guild in self.bot.guilds:
            for voice_channel in guild.voice_channels:
                for member in voice_channel.members:
                    if member.bot:
                        continue
                    ensure_user(str(guild.id), str(member.id))
                    set_voice_joined_at(str(guild.id), str(member.id), now_ms)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or message.guild is None:
            return

        guild_id = str(message.guild.id)
        user_id = str(message.author.id)
        config = get_guild_config(guild_id)
        user = ensure_user(guild_id, user_id)

        now = int(time.time() * 1000)
        cooldown_ms = config["messageCooldownSec"] * 1000
        if now - user["lastMessageAt"] < cooldown_ms:
            return

        touch_last_message(guild_id, user_id, now)
        xp_grant = grant_xp(guild_id, user_id, config["xpPerMessage"])
        progress = record_chat_activity(guild_id, user_id)

        if xp_grant.leveled_up:
            try:
                await message.channel.send(
                    f"🎉 {message.author.mention} leveled up to **level {xp_grant.level}**!"
                )
            except discord.DiscordException:
                pass

        await _announce_completions(message.channel, message.author, progress.completions)

    @commands.Cog.listener()
    async def on_voice_state_update(
        self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState
    ) -> None:
        if member.bot:
            return

        guild_id = str(member.guild.id)
        user_id = str(member.id)
        now_ms = int(time.time() * 1000)

        joined_voice = before.channel is None and after.channel is not None
        left_voice = before.channel is not None and after.channel is None

        if joined_voice:
            ensure_user(guild_id, user_id)
            set_voice_joined_at(guild_id, user_id, now_ms)
            return

        if left_voice:
            user = ensure_user(guild_id, user_id)
            joined_at = user.get("voiceJoinedAt")
            set_voice_joined_at(guild_id, user_id, None)
            if not joined_at:
                return

            minutes = (now_ms - joined_at) // 60_000
            if minutes <= 0:
                return

            config = get_guild_config(guild_id)
            grant_xp(guild_id, user_id, minutes * config["xpPerVoiceMinute"])
            progress = record_voice_minutes(guild_id, user_id, minutes)

            if progress.completions:
                text_channel = member.guild.system_channel
                if text_channel is not None:
                    await _announce_completions(text_channel, member, progress.completions)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        if member.bot:
            return
        try:
            await member.send(
                "Welcome! Run `/onboard` in the server to answer a few quick questions "
                "and start receiving quests tailored to you."
            )
        except discord.DiscordException:
            pass


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ListenersCog(bot))
