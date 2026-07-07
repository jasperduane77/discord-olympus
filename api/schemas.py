from pydantic import BaseModel


class UserSummary(BaseModel):
    user_id: str
    xp: int
    level: int
    onboarded: bool


class QuestOut(BaseModel):
    id: int
    template_id: str
    scope: str
    title: str
    description: str
    objective_type: str
    target: int
    progress: int
    xp_reward: int
    status: str


class ProfileOut(BaseModel):
    user_id: str
    xp: int
    level: int
    onboarded: bool
    attributes: dict[str, str]
    active_quests: list[QuestOut]


class LeaderboardEntryOut(BaseModel):
    rank: int
    user_id: str
    xp: int
    level: int


class GuildConfigOut(BaseModel):
    guild_id: str
    xp_per_message: int
    message_cooldown_sec: int
    xp_per_voice_minute: int
    daily_quest_count: int
