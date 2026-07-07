import asyncio
import logging

import discord
from discord.ext import commands

from core.config import config

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("olympus")

EXTENSIONS = [
    "bot.cogs.onboarding",
    "bot.cogs.profile",
    "bot.cogs.quests",
    "bot.cogs.leaderboard",
    "bot.cogs.admin",
    "bot.cogs.listeners",
    "bot.jobs.daily_reset",
]


def build_bot() -> commands.Bot:
    intents = discord.Intents.default()
    intents.members = True  # required to assign attribute roles and list onboarded members
    intents.voice_states = True  # required for voice-time XP tracking

    bot = commands.Bot(command_prefix="!", intents=intents)

    @bot.event
    async def on_ready() -> None:
        log.info("Logged in as %s (%s)", bot.user, bot.user.id if bot.user else "?")
        if config.dev_guild_id:
            guild = discord.Object(id=int(config.dev_guild_id))
            bot.tree.copy_global_to(guild=guild)
            synced = await bot.tree.sync(guild=guild)
            log.info("Synced %d command(s) to dev guild %s", len(synced), config.dev_guild_id)
        else:
            synced = await bot.tree.sync()
            log.info("Synced %d command(s) globally", len(synced))

    return bot


async def main() -> None:
    if not config.discord_token:
        raise RuntimeError("DISCORD_TOKEN is not set - the bot cannot log in without it.")

    bot = build_bot()
    async with bot:
        for extension in EXTENSIONS:
            await bot.load_extension(extension)
        await bot.start(config.discord_token)


if __name__ == "__main__":
    asyncio.run(main())
