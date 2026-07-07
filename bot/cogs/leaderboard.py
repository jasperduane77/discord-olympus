import discord
from discord import app_commands
from discord.ext import commands

from core.database.repositories.users import get_leaderboard


class LeaderboardCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="leaderboard", description="See the top members by XP in this server.")
    async def leaderboard(self, interaction: discord.Interaction) -> None:
        if interaction.guild_id is None:
            await interaction.response.send_message(
                "This command only works in a server.", ephemeral=True
            )
            return

        rows = get_leaderboard(str(interaction.guild_id), limit=10)
        if not rows:
            await interaction.response.send_message("No one has earned XP yet.")
            return

        medals = ["🥇", "🥈", "🥉"]
        lines = []
        for i, row in enumerate(rows):
            prefix = medals[i] if i < len(medals) else f"{i + 1}."
            lines.append(f"{prefix} <@{row['userId']}> — Level {row['level']} ({row['xp']} XP)")

        embed = discord.Embed(
            title="🏆 Leaderboard", description="\n".join(lines), color=discord.Color.gold()
        )
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(LeaderboardCog(bot))
