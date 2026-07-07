import discord
from discord import app_commands
from discord.ext import commands

from bot.onboarding_view import OnboardingView, build_question_embed


class OnboardingCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="onboard",
        description="Answer a few questions so the bot can hand you personal quests.",
    )
    async def onboard(self, interaction: discord.Interaction) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(
                "This command only works in a server.", ephemeral=True
            )
            return

        view = OnboardingView(interaction.user.id)
        await interaction.response.send_message(
            embed=build_question_embed(0), view=view, ephemeral=True
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(OnboardingCog(bot))
