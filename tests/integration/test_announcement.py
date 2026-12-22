"""One announcement per release, whatever happens (specification section 4.3, A65)."""

from __future__ import annotations

import asyncio
import contextlib
import json
from pathlib import Path

import pytest

from noroshi.application.ports import DeliveryError
from noroshi.release import RELEASE_NOTES, notes_url, order
from noroshi.storage import backup
from noroshi.workers import announcement as module
from noroshi.workers.announcement import Announcement, Record, read, write
from tests.integration.rig import Rig
from tests.support import CHANNEL

OLD, NEW, NEWER = "2026-12-20", "2026-12-22", "2026-12-22-2"
REFUSED = DeliveryError("http_403_50013")


class PowerCut(BaseException):
    """Ends the process at this very point."""


class Channel:
    """Counts what was asked of Discord."""

    def __init__(self) -> None:
        self.ready = True
        self.sent: list[tuple[int, str]] = []
        self.attempts = 0
        self.failures: list[BaseException] = []
        self.hang: asyncio.Event | None = None

    def available(self) -> bool:
        return self.ready

    async def announce_release(self, channel_id: int, release: str) -> None:
        self.attempts += 1
        if self.hang is not None:
            await self.hang.wait()
        if self.failures:
            raise self.failures.pop(0)
        self.sent.append((channel_id, release))


class Stage:
    def __init__(self, rig: Rig) -> None:
        self.rig = rig
        self.channel = Channel()
        self.path = rig.path.with_name(module.FILE_NAME)
        self.slept = 0.0

    async def _sleep(self, seconds: float) -> None:
        self.slept += seconds
        self.rig.clock.advance(round(seconds))
        await asyncio.sleep(0)

    async def start(self, release: str = NEW) -> int:
        """One process of one release; returns how many announcements it sent."""
        before = len(self.channel.sent)
        announcement = Announcement(
            self.rig.tracker,
            self.channel,
            self.rig.clock,
            self.rig.path,
            release,
            sleep=self._sleep,
        )
        announcement.prepare()
        await announcement.run()
        return len(self.channel.sent) - before


@pytest.fixture
async def stage(rig: Rig) -> Stage:
    """An installation of a release that knew no announcements, with a channel."""
    await rig.tracker.set_notification_channel(rig.admin(), CHANNEL)
    return Stage(rig)


async def test_a65_once_per_release(stage: Stage) -> None:
    assert [await stage.start() for _ in range(3)] == [1, 0, 0]
    assert stage.channel.sent == [(CHANNEL, NEW)]
    assert read(stage.path) == Record(announced=NEW)
    assert str(CHANNEL) not in stage.path.read_text(encoding="utf-8")


async def test_a65_skipped_release_rollback_and_return(stage: Stage) -> None:
    assert await stage.start(OLD) == 1
    assert await stage.start(NEWER) == 1  # NEW was skipped
    assert await stage.start(NEW) == 0
    assert await stage.start(OLD) == 0
    assert await stage.start(NEWER) == 0
    assert await stage.start("2026-12-22-10") == 1  # not older than -2


async def test_a65_rollback_while_the_newer_release_is_still_waiting(stage: Stage) -> None:
    write(stage.path, Record(OLD, NEWER, stage.rig.clock.now(), attempting=False))
    assert await stage.start(NEW) == 0
    assert await stage.start(NEWER) == 1


async def test_a65_first_installation_announces_nothing(tmp_path: Path) -> None:
    rig = Rig(tmp_path / "new" / "noroshi.sqlite3")
    rig.path.parent.mkdir()
    stage = Stage(rig)
    # The application calls this before it creates the database.
    Announcement(None, stage.channel, rig.clock, rig.path, NEW).prepare()  # type: ignore[arg-type]
    await rig.start()
    await rig.tracker.set_notification_channel(rig.admin(), CHANNEL)
    assert await stage.start() == 0
    assert await stage.start(NEWER) == 1
    await rig.stop()


async def test_a65_no_channel_at_the_first_start(rig: Rig) -> None:
    stage = Stage(rig)
    assert await stage.start() == 0
    await rig.tracker.set_notification_channel(rig.admin(), CHANNEL)
    assert await stage.start() == 0
    assert await stage.start(NEWER) == 1


async def test_a65_restored_database(stage: Stage, tmp_path: Path) -> None:
    saved = backup.create_backup(
        stage.rig.path, tmp_path / "b", backup.MANUAL, stage.rig.clock.now()
    )
    assert await stage.start() == 1
    await stage.rig.stop()
    for file in stage.rig.path.parent.glob("noroshi.sqlite3*"):
        file.unlink()
    # Even a start without a database in between changes nothing.
    Announcement(None, stage.channel, stage.rig.clock, stage.rig.path, NEW).prepare()  # type: ignore[arg-type]
    backup.restore(saved, stage.rig.path)
    await stage.rig.start()
    assert await stage.start() == 0


@pytest.mark.parametrize(
    "content",
    [
        "",
        "{",
        "[]",
        "null",
        '{"version": 2, "announced": null, "unfinished": null}',
        '{"version": 1, "announced": "x", "unfinished": null, "first_attempt_at": null,'
        ' "attempting": false}',
        '{"version": 1, "announced": null, "unfinished": null, "first_attempt_at": "1",'
        ' "attempting": false}',
        '{"version": 1, "announced": null, "unfinished": null, "first_attempt_at": null,'
        ' "attempting": 0}',
    ],
)
async def test_a65_unreadable_record(
    stage: Stage, content: str, caplog: pytest.LogCaptureFixture
) -> None:
    stage.path.write_text(content, encoding="utf-8")
    assert await stage.start() == 0
    assert "unreadable" in caplog.text
    assert read(stage.path) == Record(announced=NEW)
    assert await stage.start(NEWER) == 1


async def test_a65_unwritable_record(stage: Stage, monkeypatch: pytest.MonkeyPatch) -> None:
    def full(*_: object) -> None:
        raise OSError(28, "no space")

    with monkeypatch.context() as patch:
        patch.setattr(module, "write", full)
        assert await stage.start() == 0
        assert stage.channel.attempts == 0
    assert await stage.start() == 1


@pytest.mark.parametrize(
    "category", ["http_403_50013", "http_429_0", "rate_limited", "network_ClientConnectorError"]
)
async def test_a65_refusal_is_repeated(stage: Stage, category: str) -> None:
    stage.channel.failures = [DeliveryError(category, retry_after=100), DeliveryError(category)]
    assert await stage.start() == 1
    assert stage.channel.attempts == 3
    assert stage.slept == 100 + 60


async def test_a65_refusal_is_given_up_after_an_hour(stage: Stage) -> None:
    begin = stage.rig.clock.now()
    stage.channel.failures = [REFUSED] * 1000
    assert await stage.start() == 0
    assert 5 < stage.channel.attempts < 15
    assert stage.rig.clock.now() - begin <= module.RETRY_SECONDS + module.MAX_BACKOFF_SECONDS
    stage.channel.failures = []
    assert await stage.start() == 0


@pytest.mark.parametrize(("away", "sent"), [(3000, 1), (3700, 0)])
async def test_a65_the_hour_continues_across_a_restart(
    stage: Stage, monkeypatch: pytest.MonkeyPatch, away: int, sent: int
) -> None:
    async def cut(_: float) -> None:
        raise PowerCut

    stage.channel.failures = [REFUSED]
    with monkeypatch.context() as patch:
        patch.setattr(stage, "_sleep", cut)
        with pytest.raises(PowerCut):
            await stage.start()
    stage.rig.clock.advance(away)
    assert await stage.start() == sent
    assert await stage.start() == 0


@pytest.mark.parametrize(
    "error",
    [
        DeliveryError("http_503_0"),
        DeliveryError("network_ServerDisconnectedError"),
        DeliveryError("unexpected_ValueError"),
        TimeoutError(),
        RuntimeError("bug"),
        PowerCut(),
    ],
)
async def test_a65_an_unknown_result_is_not_repeated(stage: Stage, error: BaseException) -> None:
    stage.channel.failures = [error]
    with contextlib.suppress(PowerCut):
        assert await stage.start() == 0
    assert stage.channel.attempts == 1
    assert await stage.start() == 0
    assert stage.channel.attempts == 1


async def test_a65_no_answer_counts_as_announced(
    stage: Stage, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(module, "SEND_TIMEOUT_SECONDS", 0.01)
    stage.channel.hang = asyncio.Event()
    assert await stage.start() == 0
    assert read(stage.path) == Record(announced=NEW)


@pytest.mark.parametrize("step", range(1, 6))
async def test_a65_power_cut_at_every_write(
    stage: Stage, monkeypatch: pytest.MonkeyPatch, step: int
) -> None:
    """Before or after any of the writes: never two announcements."""
    for after in (False, True):
        stage.path.unlink(missing_ok=True)
        stage.channel.sent = []
        stage.channel.failures = [REFUSED]
        writes = 0

        def cut(path: Path, record: Record, after: bool = after) -> None:
            nonlocal writes
            writes += 1
            if after:
                write(path, record)
            if writes == step:
                raise PowerCut
            if not after:
                write(path, record)

        with monkeypatch.context() as patch:
            patch.setattr(module, "write", cut)
            with pytest.raises(PowerCut):
                await stage.start()
        await stage.start()
        await stage.start()
        assert len(stage.channel.sent) <= 1
        # Only a cut while a request was under way may cost the announcement.
        assert stage.channel.sent or step in (2, 3, 4)


async def test_a65_it_waits_for_discord(stage: Stage) -> None:
    stage.channel.ready = False
    task = asyncio.create_task(stage.start())
    await asyncio.sleep(0.05)
    assert stage.channel.attempts == 0
    stage.rig.clock.advance(86_400)  # the hour begins with the first attempt
    stage.channel.ready = True
    assert await task == 1


def test_a65_release_identifiers() -> None:
    assert order(OLD) < order(NEW) < order(NEWER) < order("2026-12-22-10") < order("2026-12-23")
    for wrong in ("", "2026-12-2", "2026-12-22-", "2026-12-22-0", "../x", "2026-12-22\n"):
        with pytest.raises(ValueError, match="identifier"):
            order(wrong)


def test_a65_the_release_belongs_to_the_newest_notes() -> None:
    root = Path(__file__).parents[2] / "doc"
    japanese = {path.stem for path in (root / "ja" / "release-notes").glob("*.md")}
    english = {path.stem for path in (root / "release-notes").glob("*.md")}
    assert japanese == english
    assert max(japanese, key=order) == RELEASE_NOTES
    assert notes_url(RELEASE_NOTES).endswith(f"/doc/ja/release-notes/{RELEASE_NOTES}.md")


def test_a65_the_record_is_plain_json(tmp_path: Path) -> None:
    path = tmp_path / "announcement.json"
    write(path, Record(OLD, NEW, 5, attempting=True))
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "version": 1,
        "announced": OLD,
        "unfinished": NEW,
        "first_attempt_at": 5,
        "attempting": True,
    }
    assert read(path) == Record(OLD, NEW, 5, attempting=True)
    assert [file.name for file in tmp_path.iterdir()] == ["announcement.json"]
