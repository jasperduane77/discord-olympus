from fastapi import FastAPI, HTTPException

from api.schemas import GuildConfigOut, LeaderboardEntryOut, ProfileOut, QuestOut
from core.database.repositories.attributes import get_attributes
from core.database.repositories.guild_config import get_guild_config
from core.database.repositories.quests import get_active_quests
from core.database.repositories.users import get_leaderboard, get_user

app = FastAPI(
    title="Discord Olympus API",
    description="Read-only API over the Olympus RPG bot's data, for a future web dashboard.",
    version="0.1.0",
)


def _quest_to_out(quest: dict) -> QuestOut:
    return QuestOut(
        id=quest["id"],
        template_id=quest["templateId"],
        scope=quest["scope"],
        title=quest["title"],
        description=quest["description"],
        objective_type=quest["objectiveType"],
        target=quest["target"],
        progress=quest["progress"],
        xp_reward=quest["xpReward"],
        status=quest["status"],
    )


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/guilds/{guild_id}/config", response_model=GuildConfigOut)
def guild_config(guild_id: str) -> GuildConfigOut:
    row = get_guild_config(guild_id)
    return GuildConfigOut(
        guild_id=row["guildId"],
        xp_per_message=row["xpPerMessage"],
        message_cooldown_sec=row["messageCooldownSec"],
        xp_per_voice_minute=row["xpPerVoiceMinute"],
        daily_quest_count=row["dailyQuestCount"],
    )


@app.get("/guilds/{guild_id}/leaderboard", response_model=list[LeaderboardEntryOut])
def leaderboard(guild_id: str, limit: int = 10) -> list[LeaderboardEntryOut]:
    if limit < 1 or limit > 100:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 100")

    rows = get_leaderboard(guild_id, limit=limit)
    return [
        LeaderboardEntryOut(rank=i + 1, user_id=row["userId"], xp=row["xp"], level=row["level"])
        for i, row in enumerate(rows)
    ]


@app.get("/guilds/{guild_id}/users/{user_id}", response_model=ProfileOut)
def user_profile(guild_id: str, user_id: str) -> ProfileOut:
    row = get_user(guild_id, user_id)
    if row is None:
        raise HTTPException(status_code=404, detail="User not found")

    attributes = get_attributes(guild_id, user_id)
    active_quests = get_active_quests(guild_id, user_id)

    return ProfileOut(
        user_id=row["userId"],
        xp=row["xp"],
        level=row["level"],
        onboarded=row["onboardedAt"] is not None,
        attributes=attributes,
        active_quests=[_quest_to_out(q) for q in active_quests],
    )


@app.get("/guilds/{guild_id}/users/{user_id}/quests", response_model=list[QuestOut])
def user_quests(guild_id: str, user_id: str) -> list[QuestOut]:
    active_quests = get_active_quests(guild_id, user_id)
    return [_quest_to_out(q) for q in active_quests]
