import datetime

from discord.ext import commands, tasks

from core.systems.quests import reset_daily_quests

# Fires once a day at 00:00 UTC. Every guild's daily quests reset at the same
# moment; swap this for a per-guild timezone if that matters to your community.
RESET_TIME = datetime.time(hour=0, minute=0, tzinfo=datetime.timezone.utc)


class DailyResetJob(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.run_daily_reset.start()

    def cog_unload(self) -> None:
        self.run_daily_reset.cancel()

    @tasks.loop(time=RESET_TIME)
    async def run_daily_reset(self) -> None:
        for guild in self.bot.guilds:
            try:
                reset_daily_quests(str(guild.id))
            except Exception as err:  # noqa: BLE001 - keep the loop alive across guilds
                print(f"Daily quest reset failed for guild {guild.id}: {err}")

    @run_daily_reset.before_loop
    async def before_run_daily_reset(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(DailyResetJob(bot))
