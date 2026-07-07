SCHEMA = """
CREATE TABLE IF NOT EXISTS guild_config (
  guildId TEXT PRIMARY KEY,
  onboardingChannelId TEXT,
  logChannelId TEXT,
  xpPerMessage INTEGER NOT NULL DEFAULT 5,
  messageCooldownSec INTEGER NOT NULL DEFAULT 60,
  xpPerVoiceMinute INTEGER NOT NULL DEFAULT 4,
  dailyQuestCount INTEGER NOT NULL DEFAULT 1,
  createdAt INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
  guildId TEXT NOT NULL,
  userId TEXT NOT NULL,
  xp INTEGER NOT NULL DEFAULT 0,
  level INTEGER NOT NULL DEFAULT 1,
  lastMessageAt INTEGER NOT NULL DEFAULT 0,
  voiceJoinedAt INTEGER,
  onboardedAt INTEGER,
  createdAt INTEGER NOT NULL,
  PRIMARY KEY (guildId, userId)
);

CREATE TABLE IF NOT EXISTS user_attributes (
  guildId TEXT NOT NULL,
  userId TEXT NOT NULL,
  attributeKey TEXT NOT NULL,
  attributeValue TEXT NOT NULL,
  PRIMARY KEY (guildId, userId, attributeKey)
);

-- Concrete quests handed out to a member (personal) or to everyone in a guild (global).
CREATE TABLE IF NOT EXISTS user_quests (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  guildId TEXT NOT NULL,
  userId TEXT NOT NULL,
  templateId TEXT NOT NULL,
  scope TEXT NOT NULL, -- 'personal' | 'daily' | 'main'
  title TEXT NOT NULL,
  description TEXT NOT NULL,
  objectiveType TEXT NOT NULL, -- 'chat_count' | 'voice_minutes' | 'manual'
  target INTEGER NOT NULL,
  progress INTEGER NOT NULL DEFAULT 0,
  xpReward INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'active', -- 'active' | 'completed' | 'expired'
  assignedAt INTEGER NOT NULL,
  completedAt INTEGER,
  expiresAt INTEGER
);

CREATE INDEX IF NOT EXISTS idx_user_quests_lookup
  ON user_quests (guildId, userId, status);

CREATE INDEX IF NOT EXISTS idx_user_quests_template_active
  ON user_quests (guildId, userId, templateId, status);
"""
