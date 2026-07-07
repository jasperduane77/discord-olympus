import discord
from discord import app_commands
from discord.ext import commands

from core.data.onboarding_questions import find_option_label
from core.database.repositories.attributes import get_attributes
from core.database.repositories.quests import get_active_quests
from core.database.repositories.users import ensure_user
from core.systems.leveling import xp_progress


def _render_bar(into: int, needed: int, width: int = 20) -> str:
    ratio = min(1.0, max(0.0, into / needed)) if needed > 0 else 0.0
    filled = round(ratio * width)
    return "█" * filled + "░" * (width - filled)


class ProfileCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="profile", description="View your (or someone else's) level, attributes, and active quests."
    )
    @app_commands.describe(user="Whose profile to view")
    async def profile(self, interaction: discord.Interaction, user: discord.User | None = None) -> None:
        if interaction.guild_id is None:
            await interaction.response.send_message(
                "This command only works in a server.", ephemeral=True
            )
            return

        target = user or interaction.user
        guild_id = str(interaction.guild_id)
        row = ensure_user(guild_id, str(target.id))
        attributes = get_attributes(guild_id, str(target.id))
        active_quests = get_active_quests(guild_id, str(target.id))
        into, needed = xp_progress(row["xp"], row["level"])

        attribute_lines = [
            f"**{key}**: {find_option_label(key, value)}" for key, value in attributes.items()
        ]

        embed = discord.Embed(title=f"{target.display_name}'s Profile", color=discord.Color.blurple())
        embed.set_thumbnail(url=target.display_avatar.url)
        embed.add_field(name="Level", value=str(row["level"]), inline=True)
        embed.add_field(name="Total XP", value=str(row["xp"]), inline=True)
        embed.add_field(
            name="Progress to next level",
            value=f"{_render_bar(into, needed)}\n{into}/{needed} XP",
            inline=False,
        )
        embed.add_field(
            name="Attributes",
            value="\n".join(attribute_lines) if attribute_lines else "Not onboarded yet — run `/onboard`.",
            inline=False,
        )
        embed.add_field(
            name=f"Active quests ({len(active_quests)})",
            value=(
                "\n".join(
                    f"• **{q['title']}** ({q['scope']}) — {q['progress']}/{q['target']}"
                    for q in active_quests
                )
                if active_quests
                else "None right now."
            ),
            inline=False,
        )

        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ProfileCog(bot))
