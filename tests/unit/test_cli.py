from __future__ import annotations

from pathlib import Path

import pytest

from noroshi.runtime.cli import EXIT_CONFIG, EXIT_OK, main


def _env(tmp_path: Path, token: str = "synthetic-token") -> dict[str, str]:
    path = tmp_path / "token"
    path.write_text(token, encoding="utf-8")
    return {
        "NOROSHI_GUILD_ID": "1001",
        "NOROSHI_SERVER_LABEL": "example",
        "NOROSHI_DB_PATH": str(tmp_path / "noroshi.sqlite3"),
        "NOROSHI_TOKEN_FILE": str(path),
    }


def test_check_config_accepts_valid_settings(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["check-config"], _env(tmp_path)) == EXIT_OK
    assert "synthetic-token" not in "".join(capsys.readouterr())


def test_invalid_configuration_fails_without_revealing_the_token(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["check-config"], _env(tmp_path, "leaky secret")) == EXIT_CONFIG
    output = "".join(capsys.readouterr())
    assert "NOROSHI_TOKEN_FILE" in output
    assert "leaky" not in output
