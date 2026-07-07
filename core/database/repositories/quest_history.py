from core.database.db import get_connection


def has_ever_been_assigned(guild_id: str, user_id: str, template_id: str) -> bool:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) as c FROM user_quests
            WHERE guildId = ? AND userId = ? AND templateId = ?
            """,
            (guild_id, user_id, template_id),
        ).fetchone()
    return row["c"] > 0
