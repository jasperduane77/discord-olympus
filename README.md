# Discord Olympus

An RPG-style Discord bot that hands out quests based on a member's attributes
(collected during onboarding) and the server's purpose, plus a leveling
system driven by chat and voice activity.

## How it works

- **Onboarding** (`/onboard`): a select-menu wizard asks a few questions
  (shift, industry, role, introvert/extrovert by default) and stores the
  answers as attributes. Each answer also grants a matching Discord role.
- **Quests**:
  - *Personal quests* are assigned automatically based on a member's
    attributes (e.g. `personality=extrovert` → "Voice Rally").
  - *Global quests* are the same for everyone: a rotating **daily quest**
    (reset every day at 00:00 UTC) and persistent **main quests** assigned
    once at onboarding.
  - Progress on `chat_count` and `voice_minutes` quests is tracked
    automatically from real activity. `manual` quests are verified by a
    moderator via `/quest-admin complete`.
- **Leveling**: members earn XP from chat messages (rate-limited per guild),
  time spent in voice channels, and completing quests. `/profile` shows
  level, XP progress, attributes, and active quests. `/leaderboard` ranks
  the server.

The question set (`core/data/onboarding_questions.py`) and quest catalog
(`core/data/quest_catalog.py`) are plain data files — edit them to match your
server's theme without touching bot logic.

## Architecture

Two independent processes share one SQLite database:

- **`bot/`** — an always-on [discord.py](https://discordpy.readthedocs.io/)
  gateway bot. This is where all Discord-facing behavior lives: slash
  commands, the onboarding wizard, XP/quest tracking from messages and voice
  state, and the daily quest reset job.
- **`api/`** — a read-only [FastAPI](https://fastapi.tiangolo.com/) service
  exposing leaderboard/profile/quest data over HTTP, for a future web
  dashboard. It is not required for the bot to function.
- **`core/`** — shared code: database access, quest/leveling logic, and data
  catalogs, imported by both processes.

```
core/
  config.py                  environment configuration
  types.py                   shared literal types
  database/
    db.py                    SQLite connection + schema bootstrap
    schema.py                DDL
    repositories/             thin data-access functions per table
  data/
    onboarding_questions.py  the onboarding checklist (edit to reskin the bot)
    quest_catalog.py          personal/daily/main quest templates
  systems/
    leveling.py              XP curve, level-up logic
    quests.py                 quest assignment + progress tracking

bot/
  main.py                    entrypoint: builds the bot, loads cogs, logs in
  onboarding_view.py         the select-menu wizard UI
  cogs/                      slash commands + event listeners
  jobs/daily_reset.py        scheduled daily quest reset

api/
  main.py                    FastAPI app + routes
  schemas.py                 response models
```

## Setup

1. Create a Discord application and bot user at the
   [Discord Developer Portal](https://discord.com/developers/applications).
   Under **Bot**, enable the **Server Members Intent** (required to assign
   attribute roles) — **Voice State Intent** does not need a portal toggle.
2. Invite the bot to your server with the `applications.commands` and `bot`
   scopes, and at least the **Manage Roles** permission (needed to create
   attribute roles).
3. Copy `.env.example` to `.env` and fill in `DISCORD_TOKEN`. Set
   `DISCORD_DEV_GUILD_ID` to your test server's ID while developing — it
   makes slash commands sync instantly instead of waiting up to an hour for
   a global sync.
4. Create a virtual environment and install dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

5. Run the bot:

   ```bash
   python -m bot.main
   ```

6. (Optional) Run the read-only API alongside it, from the repo root:

   ```bash
   uvicorn api.main:app --host 0.0.0.0 --port 8000
   ```

Both processes read `DATABASE_PATH` from `.env` and point at the same
SQLite file, so the API always reflects what the bot has recorded.

## Customizing for your server's purpose

The spec example is a work-from-home community, but nothing here is
hardcoded to that theme:

- Edit `ONBOARDING_QUESTIONS` in `core/data/onboarding_questions.py` to ask
  whatever attributes matter for your server.
- Edit `PERSONAL_QUEST_TEMPLATES`, `DAILY_QUEST_TEMPLATES`, and
  `MAIN_QUEST_TEMPLATES` in `core/data/quest_catalog.py` to match. Personal
  quests key off `requires=(attribute_key, attribute_value)`, matching
  whatever keys your questions produce.
- Per-guild tuning (XP per message, message cooldown, XP per voice minute,
  how many daily quests to hand out) lives in the `guild_config` table —
  see `core/database/repositories/guild_config.py`.
