import time
from typing import Any, Optional

from core.database.db import get_connection


def _row_to_dict(row) -> dict[str, Any]:
    return dict(row) if row is not None else None


def ensure_user(guild_id: str, user_id: str) -> dict[str, Any]:
    now = int(time.time() * 1000)
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO users (guildId, userId, createdAt)
            VALUES (?, ?, ?)
            ON CONFLICT(guildId, userId) DO NOTHING
            """,
            (guild_id, user_id, now),
        )
        row = conn.execute(
            "SELECT * FROM users WHERE guildId = ? AND userId = ?",
            (guild_id, user_id),
        ).fetchone()
    return _row_to_dict(row)


def get_user(guild_id: str, user_id: str) -> Optional[dict[str, Any]]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE guildId = ? AND userId = ?",
            (guild_id, user_id),
        ).fetchone()
    return _row_to_dict(row)


def add_xp(guild_id: str, user_id: str, amount: int) -> dict[str, Any]:
    ensure_user(guild_id, user_id)
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET xp = xp + ? WHERE guildId = ? AND userId = ?",
            (amount, guild_id, user_id),
        )
    return get_user(guild_id, user_id)


def set_level(guild_id: str, user_id: str, level: int) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET level = ? WHERE guildId = ? AND userId = ?",
            (level, guild_id, user_id),
        )


def touch_last_message(guild_id: str, user_id: str, now_ms: int) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET lastMessageAt = ? WHERE guildId = ? AND userId = ?",
            (now_ms, guild_id, user_id),
        )


def set_voice_joined_at(guild_id: str, user_id: str, value_ms: Optional[int]) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET voiceJoinedAt = ? WHERE guildId = ? AND userId = ?",
            (value_ms, guild_id, user_id),
        )


def mark_onboarded(guild_id: str, user_id: str) -> None:
    ensure_user(guild_id, user_id)
    now = int(time.time() * 1000)
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET onboardedAt = ? WHERE guildId = ? AND userId = ?",
            (now, guild_id, user_id),
        )


def get_leaderboard(guild_id: str, limit: int = 10) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM users WHERE guildId = ? ORDER BY xp DESC LIMIT ?",
            (guild_id, limit),
        ).fetchall()
    return [_row_to_dict(r) for r in rows]


def list_onboarded_user_ids(guild_id: str) -> list[str]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT userId FROM users WHERE guildId = ? AND onboardedAt IS NOT NULL",
            (guild_id,),
        ).fetchall()
    return [r["userId"] for r in rows]
