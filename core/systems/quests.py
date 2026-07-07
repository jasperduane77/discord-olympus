import random
import time
from dataclasses import dataclass
from typing import Any

from core.data.quest_catalog import (
    DAILY_QUEST_TEMPLATES,
    MAIN_QUEST_TEMPLATES,
    PERSONAL_QUEST_TEMPLATES,
    QuestTemplate,
)
from core.database.repositories.attributes import get_attributes
from core.database.repositories.guild_config import get_guild_config
from core.database.repositories.quest_history import has_ever_been_assigned
from core.database.repositories.quests import (
    assign_quest,
    complete_quest,
    expire_scope,
    get_active_quests,
    get_active_quests_by_type,
    increment_progress,
)
from core.database.repositories.users import list_onboarded_user_ids
from core.systems.leveling import XpGrantResult, grant_xp
from core.types import ObjectiveType


def _assign_from_template(
    guild_id: str,
    user_id: str,
    template: QuestTemplate,
    expires_at: int | None = None,
) -> dict[str, Any]:
    return assign_quest(
        guild_id=guild_id,
        user_id=user_id,
        template_id=template.id,
        scope=template.scope,
        title=template.title,
        description=template.description,
        objective_type=template.objective_type,
        target=template.target,
        xp_reward=template.xp_reward,
        expires_at=expires_at,
    )


def assign_personal_quests(guild_id: str, user_id: str) -> list[dict[str, Any]]:
    """Assigns any personal quests whose attribute requirement the member now matches."""
    attributes = get_attributes(guild_id, user_id)
    assigned: list[dict[str, Any]] = []

    for template in PERSONAL_QUEST_TEMPLATES:
        if template.requires is None:
            continue
        key, value = template.requires
        if attributes.get(key) != value:
            continue
        if has_ever_been_assigned(guild_id, user_id, template.id):
            continue
        assigned.append(_assign_from_template(guild_id, user_id, template))

    return assigned


def assign_main_quests(guild_id: str, user_id: str) -> list[dict[str, Any]]:
    """Assigns global main quests to a member if they haven't received them yet."""
    assigned: list[dict[str, Any]] = []
    for template in MAIN_QUEST_TEMPLATES:
        if has_ever_been_assigned(guild_id, user_id, template.id):
            continue
        assigned.append(_assign_from_template(guild_id, user_id, template))
    return assigned


def assign_quests_after_onboarding(guild_id: str, user_id: str) -> list[dict[str, Any]]:
    """Runs onboarding-time quest assignment: personal quests plus the persistent main quest line."""
    return assign_personal_quests(guild_id, user_id) + assign_main_quests(guild_id, user_id)


def reset_daily_quests(guild_id: str) -> None:
    """Expires yesterday's daily quests and hands out a fresh batch to every
    onboarded member of the guild. Intended to run once a day via a scheduled task."""
    expire_scope(guild_id, "daily")

    config = get_guild_config(guild_id)
    member_ids = list_onboarded_user_ids(guild_id)
    expires_at = int(time.time() * 1000) + 24 * 60 * 60 * 1000
    count = config["dailyQuestCount"]

    for user_id in member_ids:
        picks = random.sample(DAILY_QUEST_TEMPLATES, k=min(count, len(DAILY_QUEST_TEMPLATES)))
        for template in picks:
            _assign_from_template(guild_id, user_id, template, expires_at)


@dataclass(frozen=True)
class QuestCompletion:
    quest: dict[str, Any]
    xp_grant: XpGrantResult


@dataclass(frozen=True)
class QuestProgressResult:
    updated_quests: list[dict[str, Any]]
    completions: list[QuestCompletion]


def _apply_progress(
    guild_id: str, user_id: str, objective_type: ObjectiveType, amount: int
) -> QuestProgressResult:
    quests = get_active_quests_by_type(guild_id, user_id, objective_type)
    completions: list[QuestCompletion] = []
    updated_quests: list[dict[str, Any]] = []

    for quest in quests:
        new_progress = quest["progress"] + amount
        completed = new_progress >= quest["target"]

        if completed:
            complete_quest(quest["id"])
            xp_grant = grant_xp(guild_id, user_id, quest["xpReward"])
            updated = {**quest, "progress": quest["target"], "status": "completed"}
            updated_quests.append(updated)
            completions.append(QuestCompletion(quest=updated, xp_grant=xp_grant))
        else:
            increment_progress(quest["id"], amount)
            updated_quests.append({**quest, "progress": new_progress})

    return QuestProgressResult(updated_quests=updated_quests, completions=completions)


def record_chat_activity(guild_id: str, user_id: str) -> QuestProgressResult:
    return _apply_progress(guild_id, user_id, "chat_count", 1)


def record_voice_minutes(guild_id: str, user_id: str, minutes: int) -> QuestProgressResult:
    if minutes <= 0:
        return QuestProgressResult(updated_quests=[], completions=[])
    return _apply_progress(guild_id, user_id, "voice_minutes", minutes)


def complete_manual_quest(guild_id: str, user_id: str, quest_id: int) -> QuestCompletion | None:
    quest = next((q for q in get_active_quests(guild_id, user_id) if q["id"] == quest_id), None)
    if quest is None:
        return None

    complete_quest(quest["id"])
    xp_grant = grant_xp(guild_id, user_id, quest["xpReward"])
    return QuestCompletion(
        quest={**quest, "status": "completed", "progress": quest["target"]}, xp_grant=xp_grant
    )
