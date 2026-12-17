from __future__ import annotations

from pathlib import Path

import pytest

from noroshi.runtime.cli import EXIT_CONFIG, EXIT_FAILURE, EXIT_OK, main
from noroshi.storage.database import Database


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


def test_run_reports_configuration_errors_after_a_pause(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    pauses: list[int] = []
    monkeypatch.setattr("noroshi.runtime.cli._pause", pauses.append)
    assert main(["run"], {**_env(tmp_path), "NOROSHI_GUILD_ID": ""}) == EXIT_CONFIG
    assert "NOROSHI_GUILD_ID is required" in capsys.readouterr().out
    assert pauses == [30]


def test_run_reports_failures_without_the_token(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    async def fail(*_: object) -> None:
        raise RuntimeError("failed with synthetic-token")

    pauses: list[int] = []
    monkeypatch.setattr("noroshi.runtime.cli._pause", pauses.append)
    monkeypatch.setattr("noroshi.runtime.cli._serve", fail)
    env = {**_env(tmp_path), "NOROSHI_STARTUP_FAILURE_DELAY_SECONDS": "5"}
    assert main(["run"], env) == EXIT_FAILURE
    output = capsys.readouterr().out
    assert "[redacted]" in output
    assert "synthetic-token" not in output
    assert pauses == [5]


def test_healthcheck_fails_without_a_running_bot(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["healthcheck"], _env(tmp_path)) == EXIT_FAILURE
    assert "not readable" in capsys.readouterr().out


async def test_backup_verify_and_restore(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    env = _env(tmp_path)
    assert main(["backup"], env) == EXIT_FAILURE  # there is no database yet
    database = Database(tmp_path / "noroshi.sqlite3")
    await database.open(0)
    try:
        assert main(["backup"], env) == EXIT_OK
    finally:
        await database.close()
    (saved,) = (tmp_path / "backups").iterdir()
    target = tmp_path / "restored.sqlite3"
    assert main(["verify-backup", str(saved)], {}) == EXIT_OK
    assert main(["restore", str(saved), str(target)], {}) == EXIT_OK
    assert main(["restore", str(saved), str(target)], {}) == EXIT_FAILURE
    assert "already exists" in capsys.readouterr().err
