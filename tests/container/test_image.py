"""Checks of the built image and the Compose definition. Nothing here can reach Discord.

Run with Docker available:

    docker build -t noroshi:test .
    NOROSHI_TEST_IMAGE=noroshi:test uv run pytest -m container
"""

from __future__ import annotations

import json
import os
import subprocess
import time
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

IMAGE = os.environ.get("NOROSHI_TEST_IMAGE", "")
ROOT = Path(__file__).parents[2]
TOKEN = "synthetic-token-for-container-tests"
GUILD = "1001"

READ_RECORD = "print(open('/data/announcement.json').read())"

pytestmark = [
    pytest.mark.container,
    pytest.mark.skipif(not IMAGE, reason="NOROSHI_TEST_IMAGE is not set"),
]


def docker(*arguments: str, check: bool = True, **kwargs: Any) -> str:
    result = subprocess.run(
        ["docker", *arguments],
        capture_output=True,
        encoding="utf-8",
        timeout=180,
        check=False,
        **kwargs,
    )
    output = result.stdout + result.stderr
    assert not check or result.returncode == 0, output
    return output.strip()


def wait_for(condition: Callable[[], bool], seconds: float = 60) -> None:
    deadline = time.monotonic() + seconds
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.5)


@pytest.fixture
def volumes() -> Iterator[tuple[str, str]]:
    """Named volumes for data and backups, unique to one test."""
    name = f"noroshi-test-{uuid.uuid4().hex[:8]}"
    data, backups = f"{name}-data", f"{name}-backups"
    yield data, backups
    containers = docker("ps", "--all", "--quiet", "--filter", f"volume={data}").split()
    if containers:
        docker("rm", "--force", *containers)
    docker("volume", "rm", "--force", data, backups)


def options(volumes: tuple[str, str]) -> list[str]:
    """The restrictions of compose.yaml, without any network."""
    data, backups = volumes
    return [
        *("--network", "none", "--read-only", "--cap-drop", "ALL"),
        *("--security-opt", "no-new-privileges:true", "--memory", "256m", "--pids-limit", "64"),
        *("--tmpfs", "/tmp:size=16m,mode=1777,noexec,nosuid,nodev"),
        *("--volume", f"{data}:/data", "--volume", f"{backups}:/backups"),
        *("--env", f"NOROSHI_GUILD_ID={GUILD}", "--env", "NOROSHI_SERVER_LABEL=example"),
    ]


def run_once(volumes: tuple[str, str], *command: str, check: bool = True) -> str:
    return docker("run", "--rm", *options(volumes), IMAGE, *command, check=check)


def python(container: str, code: str) -> str:
    return docker("exec", container, "python", "-c", code)


def start(volumes: tuple[str, str]) -> str:
    """Start the bot with a synthetic token that is copied into the data volume."""
    write = (
        "import os,pathlib; p=pathlib.Path('/data/token');"
        f" p.write_text('{TOKEN}') if not p.exists() else None"
    )
    docker("run", "--rm", *options(volumes), "--entrypoint", "python", IMAGE, "-c", write)
    return docker(
        "run",
        "--detach",
        *options(volumes),
        *("--env", "NOROSHI_TOKEN_FILE=/data/token"),
        IMAGE,
    )


def test_a35_image_contents_and_metadata() -> None:
    (image,) = json.loads(docker("image", "inspect", IMAGE))
    config = image["Config"]
    assert config["User"] == "10001:10001"
    assert not config.get("ExposedPorts")
    assert config["Entrypoint"] == ["python", "-m", "noroshi"]
    assert "healthcheck" in config["Healthcheck"]["Test"]
    assert "GUILD" not in str(config["Env"])
    history = docker("history", "--no-trunc", IMAGE)
    assert "synthetic-token" not in history
    listing = "import os;print(sorted(os.listdir('/')), os.path.exists('/app/bin/uv'), os.getuid())"
    output = docker("run", "--rm", "--entrypoint", "python", IMAGE, "-c", listing)
    assert "'src'" not in output
    assert output.endswith("False 10001")


def test_a24_a25_lifecycle_under_compose_restrictions(volumes: tuple[str, str]) -> None:
    container = start(volumes)
    healthy = ("exec", container, "python", "-m", "noroshi", "healthcheck")
    wait_for(lambda: docker(*healthy, check=False) == "healthy")

    # Discord is unreachable: the bot keeps running and says why in its log.
    logs = docker("logs", container)
    assert "login failed; trying again" in logs
    assert TOKEN not in logs
    for line in logs.splitlines():
        json.loads(line)

    # One process per database, even if somebody starts a second container.
    second = run_once(
        volumes, "--help"
    )  # the entry point itself works while the first one is running
    assert "healthcheck" in second
    conflict = docker(
        "run",
        "--rm",
        *options(volumes),
        *("--env", "NOROSHI_TOKEN_FILE=/data/token"),
        *("--env", "NOROSHI_STARTUP_FAILURE_DELAY_SECONDS=0"),
        IMAGE,
        check=False,
    )
    assert "another Noroshi process is using this database" in conflict

    # Online backup of the running database, then a restore to a separate path.
    insert = (
        "import sqlite3; c=sqlite3.connect('/data/noroshi.sqlite3');"
        'c.execute("UPDATE guild_settings SET notification_channel_id=3001"); c.commit()'
    )
    python(container, insert)
    saved = docker("exec", container, "python", "-m", "noroshi", "backup").split(": ")[1]
    restored = run_once(volumes, "restore", saved, "/data/restored.sqlite3")
    assert "schema version" in restored
    read = (
        "import sqlite3,sys;"
        "print(sqlite3.connect(sys.argv[1] if len(sys.argv)>1 else '/data/restored.sqlite3')"
        ".execute('SELECT notification_channel_id FROM guild_settings').fetchone())"
    )
    assert python(container, read) == "(3001,)"

    # SIGTERM ends the process cleanly and well within the grace period.
    started = time.monotonic()
    docker("stop", "--time", "30", container)
    assert time.monotonic() - started < 25
    (state,) = json.loads(docker("inspect", container))
    assert state["State"]["ExitCode"] == 0
    assert '"message": "stopped"' in docker("logs", container)

    # A replacement container continues with the same data.
    docker("rm", container)
    replacement = start(volumes)
    wait_for(lambda: "timers restored" in docker("logs", replacement))
    live = read.replace("/data/restored.sqlite3", "/data/noroshi.sqlite3")
    assert python(replacement, live) == "(3001,)"
    # The first installation was recorded, so the channel set later gets no announcement.
    record = json.loads(python(replacement, READ_RECORD))
    assert record["announced"]
    assert record["unfinished"] is None

    # The same data, as left by a release without announcements: this one is to be announced, and
    # waits for Discord without an attempt.
    docker("stop", "--time", "30", replacement)
    remove = "import os; os.remove('/data/announcement.json')"
    docker("run", "--rm", *options(volumes), "--entrypoint", "python", IMAGE, "-c", remove)
    updated = start(volumes)
    wait_for(lambda: "timers restored" in docker("logs", updated))
    exists = "import os; print(os.path.exists('/data/announcement.json'))"
    wait_for(lambda: python(updated, exists) == "True")
    waiting = json.loads(python(updated, READ_RECORD))
    assert waiting["unfinished"] == record["announced"]
    assert (waiting["announced"], waiting["attempting"]) == (None, False)


def test_a25_failed_start_exits_nonzero_after_a_pause(volumes: tuple[str, str]) -> None:
    container = docker(
        "run",
        "--detach",
        *options(volumes),
        *("--env", "NOROSHI_STARTUP_FAILURE_DELAY_SECONDS=2"),
        IMAGE,
    )
    assert docker("wait", container) == "2"
    assert "NOROSHI_TOKEN_FILE" in docker("logs", container)


def test_failed_start_can_be_stopped_during_the_pause(volumes: tuple[str, str]) -> None:
    container = docker("run", "--detach", *options(volumes), IMAGE)
    wait_for(lambda: "configuration error" in docker("logs", container))
    started = time.monotonic()
    docker("stop", "--time", "30", container)
    assert time.monotonic() - started < 15


def test_a35_compose_definition(tmp_path: Path) -> None:
    settings = tmp_path / "settings"
    settings.write_text(
        "NOROSHI_IMAGE=example\nNOROSHI_GUILD_ID=1001\nNOROSHI_SERVER_LABEL=example\n"
        "NOROSHI_HOST_TOKEN_FILE=/srv/example/token\nNOROSHI_HOST_BACKUP_DIR=/srv/example/backups\n",
        encoding="utf-8",
    )
    compose = ("compose", "--file", str(ROOT / "compose.yaml"), "--env-file", str(settings))
    result = json.loads(docker(*compose, "config", "--format", "json"))
    (service,) = result["services"].values()
    for forbidden in ("ports", "expose", "privileged", "network_mode", "cap_add", "devices", "pid"):
        assert not service.get(forbidden), forbidden
    assert service["read_only"] is True
    assert service["cap_drop"] == ["ALL"]
    assert service["security_opt"] == ["no-new-privileges:true"]
    assert service["user"] == "10001:10001"
    assert service["restart"] == "unless-stopped"
    assert service["mem_limit"]
    assert service["cpus"]
    assert service["logging"]["options"]["max-size"]
    mounts = {mount["target"]: mount for mount in service["volumes"]}
    assert mounts.keys() == {"/data", "/backups"}
    assert mounts["/data"]["type"] == "volume"
    assert "docker.sock" not in json.dumps(result)

    # Missing settings stop Compose instead of starting a half-configured bot.
    settings.write_text("NOROSHI_IMAGE=example\n", encoding="utf-8")
    environment = {k: v for k, v in os.environ.items() if not k.startswith("NOROSHI_")}
    assert "set NOROSHI_" in docker(*compose, "config", check=False, env=environment)


def test_a24_a35_compose_deployment(tmp_path: Path) -> None:
    """The real Compose file with a host token file and backup directory, cut off from the
    Internet by an internal network."""
    project = f"noroshi-test-{uuid.uuid4().hex[:8]}"
    token, backups = tmp_path / "token", tmp_path / "backups"
    token.write_text(TOKEN, encoding="utf-8")
    backups.mkdir()
    offline = tmp_path / "offline.yaml"
    offline.write_text("networks:\n  default:\n    internal: true\n", encoding="utf-8")
    settings = tmp_path / "settings"
    settings.write_text(
        f"NOROSHI_IMAGE={IMAGE}\nNOROSHI_GUILD_ID={GUILD}\nNOROSHI_SERVER_LABEL=example\n"
        f"NOROSHI_HOST_TOKEN_FILE={token.as_posix()}\n"
        f"NOROSHI_HOST_BACKUP_DIR={backups.as_posix()}\n",
        encoding="utf-8",
    )

    def as_root(command: str) -> None:
        mount = f"type=bind,source={tmp_path},target=/host"
        root = ("run", "--rm", "--user", "0", "--network", "none", "--mount", mount)
        docker(*root, "--entrypoint", "sh", IMAGE, "-c", command)

    compose = (
        *("compose", "--project-name", project, "--env-file", str(settings)),
        *("--file", str(ROOT / "compose.yaml"), "--file", str(offline)),
    )
    inside = (*compose, "exec", "--no-TTY", "noroshi", "python")
    healthy = (*inside, "-m", "noroshi", "healthcheck")
    as_root(
        "chown 10001:10001 /host/token /host/backups"
        " && chmod 400 /host/token && chmod 700 /host/backups"
    )
    try:
        docker(*compose, "up", "--detach")
        wait_for(lambda: docker(*healthy, check=False) == "healthy")
        saved = docker(*inside, "-m", "noroshi", "backup")
        assert "verified backup: /backups/noroshi-manual-" in saved
        (container,) = json.loads(docker("inspect", docker(*compose, "ps", "--quiet")))
        host = container["HostConfig"]
        assert not host["Privileged"]
        assert host["ReadonlyRootfs"]
        assert not host["PortBindings"]
        assert host["Memory"] == 256 * 1024 * 1024
        assert TOKEN not in json.dumps(container)
        # Replacing the container keeps the database: its schema is already up to date.
        docker(*compose, "up", "--detach", "--force-recreate")
        wait_for(lambda: '"migrations_applied": []' in docker(*compose, "logs", "noroshi"))

        # The restore procedure of doc/operations.md.
        docker(*compose, "down")
        aside = "mkdir /data/before-restore && mv /data/noroshi.sqlite3* /data/before-restore/"
        docker(*compose, "run", "--rm", "--entrypoint", "sh", "noroshi", "-c", aside)
        backup = saved.split(": ")[1].strip()
        docker(*compose, "run", "--rm", "noroshi", "restore", backup, "/data/noroshi.sqlite3")
        docker(*compose, "up", "--detach")
        wait_for(lambda: docker(*healthy, check=False) == "healthy")
    finally:
        docker(*compose, "down", "--volumes", check=False)
        owner = f"{os.getuid()}:{os.getgid()}" if hasattr(os, "getuid") else "0:0"
        as_root(f"chown -R {owner} /host && chmod -R u+rwX /host")
