import discord
from discord import app_commands
from discord.ext import commands

from core.database.repositories.quests import get_active_quests
from core.systems.quests import complete_manual_quest, reset_daily_quests


class AdminCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    quest_admin = app_commands.Group(
        name="quest-admin",
        description="Moderator tools for managing quests.",
        default_permissions=discord.Permissions(manage_guild=True),
    )

    @quest_admin.command(name="complete", description="Verify and complete a member's manual quest.")
    @app_commands.describe(member="The member whose quest to complete", quest_id="The quest's ID (see /quests)")
    async def complete(self, interaction: discord.Interaction, member: discord.Member, quest_id: int) -> None:
        if interaction.guild_id is None:
            await interaction.response.send_message("This command only works in a server.", ephemeral=True)
            return

        guild_id = str(interaction.guild_id)
        result = complete_manual_quest(guild_id, str(member.id), quest_id)
        if result is None:
            await interaction.response.send_message(
                f"No active quest with ID {quest_id} found for {member.mention}.", ephemeral=True
            )
            return

        message = f"✅ Marked **{result.quest['title']}** complete for {member.mention} (+{result.quest['xpReward']} XP)."
        if result.xp_grant.leveled_up:
            message += f"\n🎉 {member.mention} leveled up to **level {result.xp_grant.level}**!"
        await interaction.response.send_message(message)

    @quest_admin.command(name="list-active", description="List a member's active quests with their IDs.")
    @app_commands.describe(member="The member to inspect")
    async def list_active(self, interaction: discord.Interaction, member: discord.Member) -> None:
        if interaction.guild_id is None:
            await interaction.response.send_message("This command only works in a server.", ephemeral=True)
            return

        active = get_active_quests(str(interaction.guild_id), str(member.id))
        if not active:
            await interaction.response.send_message(f"{member.mention} has no active quests.", ephemeral=True)
            return

        lines = [
            f"`#{q['id']}` **{q['title']}** ({q['scope']}, {q['objectiveType']}) — {q['progress']}/{q['target']}"
            for q in active
        ]
        await interaction.response.send_message("\n".join(lines), ephemeral=True)

    @quest_admin.command(name="reset-daily", description="Force a daily quest reset for this server right now.")
    async def reset_daily(self, interaction: discord.Interaction) -> None:
        if interaction.guild_id is None:
            await interaction.response.send_message("This command only works in a server.", ephemeral=True)
            return

        reset_daily_quests(str(interaction.guild_id))
        await interaction.response.send_message("Daily quests have been reset for this server.", ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AdminCog(bot))
