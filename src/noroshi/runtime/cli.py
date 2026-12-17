"""Operator command line.

Maintenance commands need only the database and backup settings, so they also work without the
token and while the application is running or broken.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
import signal
import sqlite3
import sys
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from types import FrameType

from noroshi.application.ports import SystemClock
from noroshi.runtime.config import (
    STARTUP_FAILURE_DELAY_SECONDS,
    Config,
    ConfigError,
    load_config,
    read_token,
)
from noroshi.runtime.lock import AlreadyRunningError
from noroshi.runtime.logs import configure_logging
from noroshi.storage import backup
from noroshi.storage.backup import BackupError
from noroshi.storage.schema import SchemaError
from noroshi.workers import health

log = logging.getLogger(__name__)

EXIT_OK = 0
EXIT_FAILURE = 1
EXIT_CONFIG = 2


def _is_expected(error: Exception) -> bool:
    """Whether the reason says everything, so that a traceback would only be noise."""
    import discord

    from noroshi.workers.scheduler import WorkerFailedError

    known = (AlreadyRunningError, BackupError, SchemaError, WorkerFailedError, sqlite3.Error)
    return isinstance(error, (*known, discord.LoginFailure))


async def _serve(config: Config, token: str) -> None:
    # Imported here because the healthcheck runs often and must stay light.
    from noroshi.runtime.app import Application

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()

    def request_stop(*_: object) -> None:
        loop.call_soon_threadsafe(stop.set)

    for number in (signal.SIGTERM, signal.SIGINT):
        signal.signal(number, request_stop)
    await Application(config, token, SystemClock()).run(stop)


def _pause(seconds: int) -> None:
    """Delay a failed start so that an automatic restart does not become a rapid loop."""

    def leave(_: int, __: FrameType | None) -> None:
        raise SystemExit(EXIT_FAILURE)

    for number in (signal.SIGTERM, signal.SIGINT):
        signal.signal(number, leave)
    time.sleep(seconds)


def _run(env: Mapping[str, str]) -> int:
    configure_logging("INFO")
    delay = STARTUP_FAILURE_DELAY_SECONDS
    try:
        config = load_config(env)
        delay = config.startup_failure_delay_seconds
        formatter = configure_logging(config.log_level)
        token = read_token(config.token_file)
        formatter.redact(token)
        asyncio.run(_serve(config, token))
        return EXIT_OK
    except ConfigError as error:
        log.critical("configuration error", extra={"error": str(error)})
        code = EXIT_CONFIG
    except Exception as error:
        if _is_expected(error):
            log.critical("failed", extra={"error": f"{type(error).__name__}: {error}"})
        else:
            log.critical("failed unexpectedly", exc_info=True)
        code = EXIT_FAILURE
    _pause(delay)
    return code


def _healthcheck(env: Mapping[str, str]) -> int:
    found = health.problems(load_config(env).health_path, SystemClock().now())
    print("\n".join(found) if found else "healthy")
    return EXIT_FAILURE if found else EXIT_OK


def _check_config(env: Mapping[str, str]) -> int:
    read_token(load_config(env).token_file)
    print("configuration is valid")
    return EXIT_OK


def _backup(env: Mapping[str, str]) -> int:
    config = load_config(env)
    now = SystemClock().now()
    saved = backup.create_backup(config.db_path, config.backup_dir, backup.MANUAL, now)
    print(f"verified backup: {saved}")
    return EXIT_OK


def _verify(path: Path) -> int:
    print(f"intact, schema version {backup.verify(path)}")
    return EXIT_OK


def _restore(source: Path, target: Path) -> int:
    version = backup.restore(source, target)
    print(f"restored to {target}, schema version {version}")
    return EXIT_OK


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="noroshi")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("run", help="run the bot")
    commands.add_parser("check-config", help="validate settings without connecting to Discord")
    commands.add_parser("healthcheck", help="evaluate the health report of the running bot")
    commands.add_parser("backup", help="create a verified backup; safe while the bot is running")
    verify = commands.add_parser("verify-backup", help="check that a backup is intact and usable")
    verify.add_argument("file", type=Path)
    restore = commands.add_parser("restore", help="restore a backup to a new database file")
    restore.add_argument("file", type=Path)
    restore.add_argument("target", type=Path, help="must not exist yet")
    return parser


def main(argv: Sequence[str] | None = None, env: Mapping[str, str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    env = os.environ if env is None else env
    try:
        match arguments.command:
            case "run":
                return _run(env)
            case "healthcheck":
                return _healthcheck(env)
            case "backup":
                return _backup(env)
            case "verify-backup":
                return _verify(arguments.file)
            case "restore":
                return _restore(arguments.file, arguments.target)
            case _:
                return _check_config(env)
    except ConfigError as error:
        print(f"configuration error: {error}", file=sys.stderr)
        return EXIT_CONFIG
    except BackupError as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_FAILURE
