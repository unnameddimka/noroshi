from __future__ import annotations

import io
import logging
from pathlib import Path

import pytest

from noroshi.runtime.config import Config, ConfigError, load_config, read_token
from noroshi.runtime.logs import configure_logging

REQUIRED = {
    "NOROSHI_GUILD_ID": "1001",
    "NOROSHI_SERVER_LABEL": "テスト鯖",
    "NOROSHI_DB_PATH": "/data/noroshi.sqlite3",
    "NOROSHI_TOKEN_FILE": "/run/secrets/token",
}


def test_a01_defaults_match_the_specification() -> None:
    config = load_config(REQUIRED)
    assert isinstance(config, Config)
    assert config.guild_id == 1001
    assert config.default_delay_seconds == 30
    assert config.tick_seconds == 5
    assert config.dashboard_refresh_seconds == 60
    assert config.history_days == 90
    assert config.interaction_days == 7
    assert config.backup_days >= 7


@pytest.mark.parametrize("name", sorted(REQUIRED))
@pytest.mark.parametrize("value", [None, "", "   "])
def test_a01_missing_required_value_is_rejected(name: str, value: str | None) -> None:
    env = dict(REQUIRED)
    if value is None:
        del env[name]
    else:
        env[name] = value
    with pytest.raises(ConfigError, match=name):
        load_config(env)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("NOROSHI_GUILD_ID", "0"),
        ("NOROSHI_GUILD_ID", "abc"),
        ("NOROSHI_GUILD_ID", "-5"),
        ("NOROSHI_GUILD_ID", "9" * 30),
        ("NOROSHI_SERVER_LABEL", "x" * 81),
        ("NOROSHI_SERVER_LABEL", "a\nb"),
        ("NOROSHI_DEFAULT_DELAY_SECONDS", "0"),
        ("NOROSHI_DEFAULT_DELAY_SECONDS", "1.5"),
        ("NOROSHI_DEFAULT_DELAY_SECONDS", "-30"),
        ("NOROSHI_DEFAULT_DELAY_SECONDS", "9" * 25),
        ("NOROSHI_TICK_SECONDS", "0"),
        ("NOROSHI_BACKUP_DAYS", "6"),
        ("NOROSHI_LOG_LEVEL", "LOUD"),
        ("NOROSHI_PANEL_FEEDBACK_SECONDS", "9"),
        ("NOROSHI_PANEL_FEEDBACK_SECONDS", "86401"),
        ("NOROSHI_PANEL_FEEDBACK_SECONDS", "0"),
        ("NOROSHI_PANEL_FEEDBACK_SECONDS", "-1"),
        ("NOROSHI_PANEL_FEEDBACK_SECONDS", "30.5"),
        ("NOROSHI_PANEL_FEEDBACK_SECONDS", "off"),
        ("NOROSHI_DIRECT_SEARCH", "maybe"),
        ("NOROSHI_DIRECT_SEARCH", "2"),
    ],
)
def test_invalid_value_is_rejected(name: str, value: str) -> None:
    with pytest.raises(ConfigError, match=name):
        load_config({**REQUIRED, name: value})


@pytest.mark.parametrize(("value", "seconds"), [("", 300), ("10", 10), ("86400", 86_400)])
def test_a43_feedback_lifetime_default_and_boundaries(value: str, seconds: int) -> None:
    env = {**REQUIRED, "NOROSHI_PANEL_FEEDBACK_SECONDS": value}
    assert load_config(env).panel_feedback_seconds == seconds


def test_token_is_read_and_trimmed(tmp_path: Path) -> None:
    path = tmp_path / "token"
    path.write_text("synthetic-token\n", encoding="utf-8")
    assert read_token(path) == "synthetic-token"


@pytest.mark.parametrize("content", [b"", b"  \n", b"leaky secret", b"\xff\xfeleaky"])
def test_token_errors_never_contain_file_content(tmp_path: Path, content: bytes) -> None:
    path = tmp_path / "token"
    path.write_bytes(content)
    with pytest.raises(ConfigError) as caught:
        read_token(path)
    assert "leaky" not in str(caught.value)
    assert caught.value.__cause__ is None


def test_missing_token_file_is_reported(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="does not exist"):
        read_token(tmp_path / "absent")


def test_logs_are_json_and_redact_registered_secrets() -> None:
    root = logging.getLogger()
    saved = (root.handlers, root.level)
    stream = io.StringIO()
    try:
        configure_logging("INFO", stream).redact("synthetic-token")
        try:
            raise ValueError("bad synthetic-token")
        except ValueError:
            logging.getLogger("test").exception("failed", extra={"detail": "synthetic-token"})
    finally:
        root.handlers, root.level = saved
    output = stream.getvalue()
    assert output.count("\n") == 1
    assert '"level": "ERROR"' in output
    assert "synthetic-token" not in output


@pytest.mark.parametrize(
    ("value", "enabled"),
    [("", False), ("false", False), ("0", False), ("OFF", False), ("true", True), ("1", True)],
)
def test_a54_direct_search_is_off_unless_switched_on(value: str, enabled: bool) -> None:
    env = {**REQUIRED, "NOROSHI_DIRECT_SEARCH": value}
    assert load_config(env).direct_search is enabled
    assert load_config(REQUIRED).direct_search is False
