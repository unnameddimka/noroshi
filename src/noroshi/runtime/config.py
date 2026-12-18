"""Deployment configuration, read from the environment and validated at startup.

Only generic defaults live here. Values that identify a deployment (guild, server label,
token) have no default, and error messages never repeat secret content.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from noroshi.domain.limits import DEFAULT_DELAY_SECONDS, MAX_DELAY_SECONDS

LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR")
MIN_BACKUP_DAYS = 7
MAX_SNOWFLAKE = 2**63 - 1
MAX_SERVER_LABEL = 80
STARTUP_FAILURE_DELAY_SECONDS = 30


class ConfigError(Exception):
    """Configuration is missing or invalid. The message is safe to log."""


@dataclass(frozen=True, slots=True)
class Config:
    guild_id: int
    server_label: str
    db_path: Path
    token_file: Path
    health_path: Path
    backup_dir: Path
    default_delay_seconds: int = DEFAULT_DELAY_SECONDS
    tick_seconds: int = 5
    dashboard_refresh_seconds: int = 60
    panel_feedback_seconds: int = 300
    history_days: int = 90
    interaction_days: int = 7
    backup_days: int = 14
    startup_failure_delay_seconds: int = STARTUP_FAILURE_DELAY_SECONDS
    log_level: str = "INFO"
    # Direct name search in the panel channel needs the privileged Message Content intent, which
    # must first be enabled for the application in the Discord Developer Portal.
    direct_search: bool = False


def _required(env: Mapping[str, str], name: str) -> str:
    value = env.get(name, "").strip()
    if not value:
        raise ConfigError(f"{name} is required")
    return value


def _integer(env: Mapping[str, str], name: str, default: int, low: int, high: int) -> int:
    raw = env.get(name, "").strip()
    if not raw:
        return default
    if not (raw.isascii() and raw.isdigit() and len(raw) <= 20):
        raise ConfigError(f"{name} must be a whole number from {low} to {high}")
    value = int(raw)
    if not low <= value <= high:
        raise ConfigError(f"{name} must be a whole number from {low} to {high}")
    return value


def _switch(env: Mapping[str, str], name: str) -> bool:
    raw = env.get(name, "").strip().lower()
    if raw in ("", "0", "false", "no", "off"):
        return False
    if raw in ("1", "true", "yes", "on"):
        return True
    raise ConfigError(f"{name} must be true or false")


def load_config(env: Mapping[str, str]) -> Config:
    """Validate `env` and build the configuration, or raise ConfigError."""
    guild_raw = _required(env, "NOROSHI_GUILD_ID")
    if not (guild_raw.isascii() and guild_raw.isdigit() and 0 < int(guild_raw) <= MAX_SNOWFLAKE):
        raise ConfigError("NOROSHI_GUILD_ID must be a Discord server ID (digits only, not zero)")

    label = _required(env, "NOROSHI_SERVER_LABEL")
    if len(label) > MAX_SERVER_LABEL or not label.isprintable():
        raise ConfigError(
            f"NOROSHI_SERVER_LABEL must be printable and at most {MAX_SERVER_LABEL} characters"
        )

    log_level = env.get("NOROSHI_LOG_LEVEL", "").strip().upper() or "INFO"
    if log_level not in LOG_LEVELS:
        raise ConfigError(f"NOROSHI_LOG_LEVEL must be one of {', '.join(LOG_LEVELS)}")

    db_path = Path(_required(env, "NOROSHI_DB_PATH"))
    return Config(
        guild_id=int(guild_raw),
        server_label=label,
        db_path=db_path,
        token_file=Path(_required(env, "NOROSHI_TOKEN_FILE")),
        health_path=Path(
            env.get("NOROSHI_HEALTH_PATH", "").strip() or db_path.parent / "health.json"
        ),
        backup_dir=Path(env.get("NOROSHI_BACKUP_DIR", "").strip() or db_path.parent / "backups"),
        default_delay_seconds=_integer(
            env, "NOROSHI_DEFAULT_DELAY_SECONDS", DEFAULT_DELAY_SECONDS, 1, MAX_DELAY_SECONDS
        ),
        tick_seconds=_integer(env, "NOROSHI_TICK_SECONDS", 5, 1, 10),
        dashboard_refresh_seconds=_integer(env, "NOROSHI_DASHBOARD_REFRESH_SECONDS", 60, 15, 3600),
        panel_feedback_seconds=_integer(env, "NOROSHI_PANEL_FEEDBACK_SECONDS", 300, 10, 86400),
        history_days=_integer(env, "NOROSHI_HISTORY_DAYS", 90, 1, 3650),
        interaction_days=_integer(env, "NOROSHI_INTERACTION_DAYS", 7, 1, 365),
        backup_days=_integer(env, "NOROSHI_BACKUP_DAYS", 14, MIN_BACKUP_DAYS, 3650),
        startup_failure_delay_seconds=_integer(
            env, "NOROSHI_STARTUP_FAILURE_DELAY_SECONDS", STARTUP_FAILURE_DELAY_SECONDS, 0, 600
        ),
        log_level=log_level,
        direct_search=_switch(env, "NOROSHI_DIRECT_SEARCH"),
    )


def read_token(path: Path) -> str:
    """Read the bot token from its protected file without ever echoing file content."""
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ConfigError("NOROSHI_TOKEN_FILE points to a file that does not exist") from None
    except (OSError, UnicodeDecodeError) as error:
        raise ConfigError(
            f"NOROSHI_TOKEN_FILE could not be read ({type(error).__name__})"
        ) from None
    token = raw.strip()
    if not token:
        raise ConfigError("NOROSHI_TOKEN_FILE points to an empty file")
    if any(character.isspace() for character in token):
        raise ConfigError("NOROSHI_TOKEN_FILE must contain only the token")
    return token
