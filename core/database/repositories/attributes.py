from core.database.db import get_connection


def set_attribute(guild_id: str, user_id: str, attribute_key: str, attribute_value: str) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO user_attributes (guildId, userId, attributeKey, attributeValue)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(guildId, userId, attributeKey)
            DO UPDATE SET attributeValue = excluded.attributeValue
            """,
            (guild_id, user_id, attribute_key, attribute_value),
        )


def set_attributes(guild_id: str, user_id: str, attributes: dict[str, str]) -> None:
    with get_connection() as conn:
        conn.executemany(
            """
            INSERT INTO user_attributes (guildId, userId, attributeKey, attributeValue)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(guildId, userId, attributeKey)
            DO UPDATE SET attributeValue = excluded.attributeValue
            """,
            [(guild_id, user_id, key, value) for key, value in attributes.items()],
        )


def get_attributes(guild_id: str, user_id: str) -> dict[str, str]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT attributeKey, attributeValue FROM user_attributes WHERE guildId = ? AND userId = ?",
            (guild_id, user_id),
        ).fetchall()
    return {row["attributeKey"]: row["attributeValue"] for row in rows}
