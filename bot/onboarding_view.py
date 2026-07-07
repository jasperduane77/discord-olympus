import discord

from core.data.onboarding_questions import ONBOARDING_QUESTIONS, find_option_label
from core.database.repositories.attributes import set_attributes
from core.database.repositories.users import mark_onboarded
from core.systems.quests import assign_quests_after_onboarding


def build_question_embed(index: int) -> discord.Embed:
    question = ONBOARDING_QUESTIONS[index]
    return discord.Embed(
        title=f"Onboarding ({index + 1}/{len(ONBOARDING_QUESTIONS)})",
        description=question.question,
        color=discord.Color.blurple(),
    )


async def _grant_attribute_role(guild: discord.Guild, member: discord.Member, label: str) -> None:
    try:
        role = discord.utils.get(guild.roles, name=label)
        if role is None:
            role = await guild.create_role(
                name=label, mentionable=False, reason="Olympus onboarding attribute role"
            )
        if role not in member.roles:
            await member.add_roles(role, reason="Olympus onboarding attribute role")
    except discord.DiscordException as err:
        print(f"Failed to grant attribute role '{label}': {err}")


class OnboardingView(discord.ui.View):
    """A one-question-at-a-time select-menu wizard. Each answer replaces the
    message's embed/view with the next question, and grants an attribute role
    along the way. The final answer saves attributes and assigns quests."""

    def __init__(self, user_id: int, index: int = 0, answers: dict[str, str] | None = None):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.index = index
        self.answers = answers or {}

        question = ONBOARDING_QUESTIONS[index]
        options = [
            discord.SelectOption(label=o.label, value=o.value, emoji=o.emoji)
            for o in question.options
        ]
        select = discord.ui.Select(placeholder=question.placeholder, options=options)

        async def on_select(interaction: discord.Interaction) -> None:
            await self._handle_answer(interaction, question.key, question.grants_role, select.values[0])

        select.callback = on_select
        self.add_item(select)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "This onboarding session isn't yours. Run `/onboard` to start your own.",
                ephemeral=True,
            )
            return False
        return True

    async def on_timeout(self) -> None:
        for item in self.children:
            item.disabled = True  # type: ignore[attr-defined]

    async def _handle_answer(
        self, interaction: discord.Interaction, key: str, grants_role: bool, chosen_value: str
    ) -> None:
        self.answers[key] = chosen_value

        if grants_role and interaction.guild is not None and isinstance(interaction.user, discord.Member):
            label = find_option_label(key, chosen_value)
            await _grant_attribute_role(interaction.guild, interaction.user, label)

        next_index = self.index + 1
        if next_index < len(ONBOARDING_QUESTIONS):
            next_view = OnboardingView(self.user_id, next_index, self.answers)
            await interaction.response.edit_message(embed=build_question_embed(next_index), view=next_view)
            return

        guild_id = str(interaction.guild_id)
        user_id = str(interaction.user.id)
        set_attributes(guild_id, user_id, self.answers)
        mark_onboarded(guild_id, user_id)
        assigned_quests = assign_quests_after_onboarding(guild_id, user_id)

        summary = discord.Embed(
            title="Onboarding complete!",
            description="Your attributes are locked in. Roles have been assigned and quests are waiting for you.",
            color=discord.Color.green(),
        )
        attr_lines = "\n".join(
            f"**{k}**: {find_option_label(k, v)}" for k, v in self.answers.items()
        )
        summary.add_field(name="Your attributes", value=attr_lines or "None", inline=False)

        if assigned_quests:
            quest_lines = "\n".join(f"• **{q['title']}** — {q['description']}" for q in assigned_quests)
        else:
            quest_lines = "None yet — check back after the next daily reset."
        summary.add_field(name=f"New quests ({len(assigned_quests)})", value=quest_lines, inline=False)

        await interaction.response.edit_message(embed=summary, view=None)
