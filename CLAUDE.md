# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Discord Olympus: an RPG-style Discord bot that onboards members via an
attribute questionnaire, then hands out personal quests (matched to those
attributes) and global quests (daily + persistent main quests), with an
XP/leveling system driven by chat activity, voice time, and quest
completion.

## Commands

Dependencies are managed with Poetry (not pip/requirements.txt).

```bash
poetry install                                          # install dependencies
poetry run python -m bot.main                            # run the Discord bot
poetry run uvicorn api.main:app --host 0.0.0.0 --port 8000  # run the read-only API (optional)
```

There is no test suite, linter, or CI configured. For a quick sanity check
after editing `core/`, exercise the logic directly rather than relying on
type-checking alone (sqlite3 and discord.py are duck-typed enough that
`py_compile` won't catch wiring bugs):

```bash
DISCORD_TOKEN=dummy DATABASE_PATH=/tmp/olympus-check.sqlite poetry run python -c "
from core.database.repositories.users import ensure_user
from core.systems.quests import assign_quests_after_onboarding
from core.database.repositories.attributes import set_attributes
set_attributes('g', 'u', {'shift': 'morning'})
print(assign_quests_after_onboarding('g', 'u'))
"
```

To verify the bot's cogs/commands load without a real Discord token or
network connection:

```bash
DISCORD_TOKEN=dummy DATABASE_PATH=/tmp/olympus-check.sqlite poetry run python -c "
import asyncio
from bot.main import build_bot, EXTENSIONS

async def check():
    bot = build_bot()
    for ext in EXTENSIONS:
        await bot.load_extension(ext)
    print([c.name for c in bot.tree.get_commands()])
    await bot.close()

asyncio.run(check())
"
```

Required env vars live in `.env.example` — copy to `.env` before running.
`DISCORD_TOKEN` is only required by `bot/`; the API doesn't need it.

## Architecture

Two independent processes share one SQLite database, coordinated through a
shared `core/` package — there is no ORM, no ASGI/ASGI-adjacent bridge
between them, just the same DB file on disk:

- **`bot/`** — the always-on discord.py gateway bot. All Discord-facing
  behavior lives here: slash commands and event listeners in `bot/cogs/`,
  the multi-step onboarding wizard in `bot/onboarding_view.py`, and the
  scheduled daily quest reset in `bot/jobs/daily_reset.py`. `bot/main.py`
  wires intents, loads cog extensions, and syncs the command tree (globally,
  or instantly to `DISCORD_DEV_GUILD_ID` if set).
- **`api/`** — a read-only FastAPI service (`api/main.py` + `api/schemas.py`)
  exposing leaderboard/profile/quest data over HTTP for a future web
  dashboard. Not required for the bot to run.
- **`core/`** — everything both processes depend on:
  - `core/database/db.py` opens a **new short-lived sqlite3 connection per
    call** (via `get_connection()`), rather than a shared pooled connection.
    This is deliberate: it keeps things safe across FastAPI's threadpool and
    across the two separate OS processes without needing a connection pool,
    at the cost of per-call connection overhead (acceptable at this scale).
    Schema (`core/database/schema.py`) is created idempotently on first
    connection via `CREATE TABLE IF NOT EXISTS`.
  - `core/database/repositories/` — one thin module per table
    (`users`, `attributes`, `quests`, `quest_history`, `guild_config`), each
    just opening a connection and running SQL. This is the only layer that
    touches SQL directly; systems and cogs should go through repositories,
    not raw queries.
  - `core/systems/leveling.py` — the XP curve (`xp_for_level`/`level_for_xp`)
    and `grant_xp`, which adds XP and recomputes/persists level in one call.
  - `core/systems/quests.py` — the quest engine: assigning personal quests by
    matching a member's stored attributes against `QuestTemplate.requires`,
    assigning main quests once, resetting daily quests guild-wide, and
    applying progress (`record_chat_activity`, `record_voice_minutes`) which
    auto-completes and grants XP when a quest's target is reached.
  - `core/data/onboarding_questions.py` and `core/data/quest_catalog.py` —
    plain data, not logic. This is the intended customization surface: the
    onboarding questionnaire and the quest pool are meant to be edited here
    to reskin the bot for a different server purpose, without touching
    `bot/` or `core/systems/`. Personal quest templates key off
    `requires=(attribute_key, attribute_value)`, which must match the `key`/
    option `value` pairs produced by `onboarding_questions.py`.

### Data flow for a new quest template

Adding a quest doesn't require touching the database layer or bot code:
1. Add a `QuestTemplate` to the appropriate list in
   `core/data/quest_catalog.py` (`PERSONAL_QUEST_TEMPLATES` needs
   `requires`; `DAILY_QUEST_TEMPLATES`/`MAIN_QUEST_TEMPLATES` don't).
2. Assignment (`core/systems/quests.py`) and progress tracking
   (`bot/cogs/listeners.py` → `record_chat_activity`/`record_voice_minutes`)
   pick it up automatically based on `objective_type` and `requires`.

### Quest objective types

`chat_count` and `voice_minutes` are tracked automatically from real
activity in `bot/cogs/listeners.py` (`on_message`, `on_voice_state_update`).
`manual` quests are never auto-completed — a moderator must run
`/quest-admin complete` (`bot/cogs/admin.py`), which calls
`core.systems.quests.complete_manual_quest`.

### Guild-level tuning

Per-guild knobs (XP per message, message cooldown, XP per voice minute,
how many daily quests to hand out) live in the `guild_config` table, not in
code — see `core/database/repositories/guild_config.py`.
