import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    discord_token: str | None
    dev_guild_id: str | None
    database_path: Path
    api_host: str
    api_port: int


def load_config() -> Config:
    """Loads shared config. `discord_token` is only required by the bot process;
    the API process doesn't need it and won't have it set in most deployments."""
    return Config(
        discord_token=os.getenv("DISCORD_TOKEN") or None,
        dev_guild_id=os.getenv("DISCORD_DEV_GUILD_ID") or None,
        database_path=Path(os.getenv("DATABASE_PATH", "./data/olympus.sqlite")).resolve(),
        api_host=os.getenv("API_HOST", "0.0.0.0"),
        api_port=int(os.getenv("API_PORT", "8000")),
    )


config = load_config()
