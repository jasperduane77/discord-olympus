import time
from typing import Any

from core.database.db import get_connection

_DEFAULTS = {
    "xpPerMessage": 5,
    "messageCooldownSec": 60,
    "xpPerVoiceMinute": 4,
    "dailyQuestCount": 1,
}


def ensure_guild_config(guild_id: str) -> dict[str, Any]:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO guild_config
                (guildId, xpPerMessage, messageCooldownSec, xpPerVoiceMinute, dailyQuestCount, createdAt)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(guildId) DO NOTHING
            """,
            (
                guild_id,
                _DEFAULTS["xpPerMessage"],
                _DEFAULTS["messageCooldownSec"],
                _DEFAULTS["xpPerVoiceMinute"],
                _DEFAULTS["dailyQuestCount"],
                int(time.time() * 1000),
            ),
        )
        row = conn.execute(
            "SELECT * FROM guild_config WHERE guildId = ?", (guild_id,)
        ).fetchone()
    return dict(row)


def get_guild_config(guild_id: str) -> dict[str, Any]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM guild_config WHERE guildId = ?", (guild_id,)
        ).fetchone()
    if row is None:
        return ensure_guild_config(guild_id)
    return dict(row)


def set_onboarding_channel(guild_id: str, channel_id: str) -> None:
    ensure_guild_config(guild_id)
    with get_connection() as conn:
        conn.execute(
            "UPDATE guild_config SET onboardingChannelId = ? WHERE guildId = ?",
            (channel_id, guild_id),
        )


def set_log_channel(guild_id: str, channel_id: str) -> None:
    ensure_guild_config(guild_id)
    with get_connection() as conn:
        conn.execute(
            "UPDATE guild_config SET logChannelId = ? WHERE guildId = ?",
            (channel_id, guild_id),
        )
