import discord
from discord import app_commands
from discord.ext import commands

from core.database.repositories.quests import get_active_quests

SCOPE_LABELS = {"personal": "Personal Quests", "daily": "Daily Quest", "main": "Main Quests"}


class QuestsCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="quests", description="View your active personal, daily, and main quests.")
    async def quests(self, interaction: discord.Interaction) -> None:
        if interaction.guild_id is None:
            await interaction.response.send_message(
                "This command only works in a server.", ephemeral=True
            )
            return

        guild_id = str(interaction.guild_id)
        user_id = str(interaction.user.id)
        active = get_active_quests(guild_id, user_id)

        if not active:
            await interaction.response.send_message(
                "You have no active quests. Run `/onboard` if you haven't yet — that's how personal quests get assigned.",
                ephemeral=True,
            )
            return

        embed = discord.Embed(title="Your Active Quests", color=discord.Color.gold())
        for scope in ("daily", "personal", "main"):
            quests_in_scope = [q for q in active if q["scope"] == scope]
            if not quests_in_scope:
                continue
            lines = []
            for q in quests_in_scope:
                marker = " (ask a mod to verify with `/quest-admin complete`)" if q["objectiveType"] == "manual" else ""
                lines.append(f"**{q['title']}** — {q['progress']}/{q['target']}\n{q['description']}{marker}")
            embed.add_field(name=SCOPE_LABELS[scope], value="\n\n".join(lines), inline=False)

        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(QuestsCog(bot))
