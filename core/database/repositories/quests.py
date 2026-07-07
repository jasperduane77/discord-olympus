import time
from typing import Any, Optional

from core.database.db import get_connection
from core.types import ObjectiveType, QuestScope


def assign_quest(
    guild_id: str,
    user_id: str,
    template_id: str,
    scope: QuestScope,
    title: str,
    description: str,
    objective_type: ObjectiveType,
    target: int,
    xp_reward: int,
    expires_at: Optional[int] = None,
) -> dict[str, Any]:
    now = int(time.time() * 1000)
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO user_quests
                (guildId, userId, templateId, scope, title, description, objectiveType,
                 target, xpReward, assignedAt, expiresAt)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                guild_id,
                user_id,
                template_id,
                scope,
                title,
                description,
                objective_type,
                target,
                xp_reward,
                now,
                expires_at,
            ),
        )
        row = conn.execute(
            "SELECT * FROM user_quests WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    return dict(row)


def get_active_quests(guild_id: str, user_id: str) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM user_quests
            WHERE guildId = ? AND userId = ? AND status = 'active'
            ORDER BY scope, id
            """,
            (guild_id, user_id),
        ).fetchall()
    return [dict(r) for r in rows]


def has_active_quest_for_template(guild_id: str, user_id: str, template_id: str) -> bool:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) as c FROM user_quests
            WHERE guildId = ? AND userId = ? AND templateId = ? AND status = 'active'
            """,
            (guild_id, user_id, template_id),
        ).fetchone()
    return row["c"] > 0


def get_active_quests_by_type(
    guild_id: str, user_id: str, objective_type: ObjectiveType
) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM user_quests
            WHERE guildId = ? AND userId = ? AND objectiveType = ? AND status = 'active'
            """,
            (guild_id, user_id, objective_type),
        ).fetchall()
    return [dict(r) for r in rows]


def increment_progress(quest_id: int, amount: int) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE user_quests SET progress = progress + ? WHERE id = ?",
            (amount, quest_id),
        )


def complete_quest(quest_id: int) -> None:
    now = int(time.time() * 1000)
    with get_connection() as conn:
        conn.execute(
            "UPDATE user_quests SET status = 'completed', completedAt = ? WHERE id = ?",
            (now, quest_id),
        )


def expire_scope(guild_id: str, scope: QuestScope) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE user_quests SET status = 'expired'
            WHERE guildId = ? AND scope = ? AND status = 'active'
            """,
            (guild_id, scope),
        )


def list_distinct_quest_users(guild_id: str) -> list[str]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT DISTINCT userId FROM user_quests WHERE guildId = ?", (guild_id,)
        ).fetchall()
    return [r["userId"] for r in rows]
