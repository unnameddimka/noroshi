"""The announcement through the real HTTP layer of discord.py, which repeats requests by itself.

A server on this computer plays Discord. It counts what it accepts, whatever it answers.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

import aiohttp
import discord
import pytest
from aiohttp import web

from noroshi.application.ports import DeliveryError
from noroshi.discord_adapter.client import NoroshiClient
from noroshi.discord_adapter.gateway import DiscordGateway
from noroshi.workers import announcement as module
from noroshi.workers.announcement import Announcement, Record, read
from tests.contract.fake_discord import BOT, user
from tests.integration.rig import Rig
from tests.support import CHANNEL, GUILD

RELEASE = "2026-12-22"
MESSAGE = {
    **{"id": "5", "channel_id": str(CHANNEL), "author": user(BOT), "content": "", "embeds": []},
    **{"attachments": [], "mentions": [], "mention_roles": [], "mention_everyone": False},
    **{"pinned": False, "tts": False, "type": 0, "components": [], "flags": 0},
    **{"timestamp": "2026-12-22T00:00:00+00:00", "edited_timestamp": None},
}


def answer(body: object, status: int = 200, headers: dict[str, str] | None = None) -> web.Response:
    """The library parses only this exact content type, which is what Discord sends."""
    exact = {"Content-Type": "application/json", **(headers or {})}
    return web.Response(body=json.dumps(body).encode(), status=status, headers=exact)


class Server:
    """Answers the attempts to send a message in the order of `script`, and accepts the rest."""

    def __init__(self) -> None:
        self.script: list[str] = []
        self.requests = 0
        self.accepted = 0

    async def message(self, request: web.Request) -> web.StreamResponse:
        await request.read()
        self.requests += 1
        match self.script.pop(0) if self.script else "accept":
            case "refuse":
                return answer({"code": 50013, "message": "x"}, status=403)
            case "busy":
                body = {"message": "x", "retry_after": 0.0, "global": False}
                return answer(body, status=429, headers={"Via": "1.1 google"})
            case "accept, answer 502":
                self.accepted += 1
                return answer({}, status=502)
            case "accept, answer 503":
                self.accepted += 1
                return answer({}, status=503)
            case "accept, cut":
                self.accepted += 1
                assert request.transport is not None
                request.transport.abort()
                return web.Response()
            case _:
                self.accepted += 1
                return answer(MESSAGE)


class Wire:
    def __init__(self, rig: Rig, server: Server, client: NoroshiClient, base: str) -> None:
        self.rig, self.server, self.client, self.base = rig, server, client, base
        self.gateway = DiscordGateway(client, GUILD)
        self.path = rig.path.with_name(module.FILE_NAME)
        self.pauses = 0

    async def _sleep(self, seconds: float) -> None:
        """Longer than Discord remembers a nonce."""
        self.pauses += 1
        self.rig.clock.advance(max(600, round(seconds)))
        discord.http.Route.BASE = self.base

    async def start(self) -> None:
        await Announcement(
            self.rig.tracker,
            self.gateway,
            self.rig.clock,
            self.rig.path,
            RELEASE,
            sleep=self._sleep,
        ).run()


@pytest.fixture
async def wire(rig: Rig, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Wire]:
    await rig.tracker.set_notification_channel(rig.admin(), CHANNEL)
    server = Server()

    async def me(_: web.Request) -> web.Response:
        return answer(user(BOT))

    app = web.Application()
    app.router.add_get("/users/@me", me)
    app.router.add_post(f"/channels/{CHANNEL}/messages", server.message)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    base = f"http://127.0.0.1:{runner.addresses[0][1]}"
    monkeypatch.setattr(discord.http.Route, "BASE", base)
    client = NoroshiClient(GUILD)
    await client._async_setup_hook()
    await client.http.static_login("synthetic-token")
    wire = Wire(rig, server, client, base)
    monkeypatch.setattr(wire.gateway, "available", lambda: True)
    # The library waits seconds between its own repetitions.
    sleep = asyncio.sleep
    monkeypatch.setattr(asyncio, "sleep", lambda seconds, *_: sleep(min(seconds, 0.001)))
    yield wire
    await client.http.close()
    await runner.cleanup()


@pytest.mark.parametrize(
    "script",
    [
        ["accept, answer 502", "refuse"],
        ["busy", "accept, answer 502", "refuse"],
        ["accept, answer 502", "busy", "refuse"],
        ["refuse", "accept, answer 502", "refuse"],
        ["accept, answer 503"],
        ["accept, cut", "refuse"],
    ],
)
async def test_a65_rev016_an_unclear_request_is_never_followed_by_a_later_one(
    wire: Wire, script: list[str]
) -> None:
    wire.server.script = list(script)
    await wire.start()
    # Where the library repeats a cut connection itself (not on every system), Discord's nonce
    # is what prevents a second message. The later attempts of the worker must not happen.
    assert wire.server.accepted == 1
    assert wire.pauses == (script[0] == "refuse")
    assert read(wire.path) == Record(announced=RELEASE)
    await wire.start()
    assert wire.server.accepted == 1


@pytest.mark.parametrize("script", [["refuse"], ["refuse", "refuse"], ["busy", "refuse"]])
async def test_a65_rev016_clear_refusals_are_still_repeated(wire: Wire, script: list[str]) -> None:
    wire.server.script = list(script)
    await wire.start()
    assert wire.server.accepted == 1
    assert wire.server.requests == len(script) + 1
    assert wire.pauses == script.count("refuse")


async def test_a65_rev016_no_connection_is_still_repeated(
    wire: Wire, unused_tcp_port: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(discord.http.Route, "BASE", f"http://127.0.0.1:{unused_tcp_port}")
    await wire.start()
    assert wire.pauses == 1
    assert wire.server.accepted == wire.server.requests == 1


async def test_a65_rev016_the_category_tells_what_happened(wire: Wire) -> None:
    wire.server.script = ["accept, answer 502", "refuse", "refuse"]
    with pytest.raises(DeliveryError) as unclear:
        await wire.gateway.announce_release(CHANNEL, RELEASE)
    assert unclear.value.category == "unconfirmed_http_403_50013"
    # Nothing is carried over to the next call.
    with pytest.raises(DeliveryError) as clear:
        await wire.gateway.announce_release(CHANNEL, RELEASE)
    assert clear.value.category == "http_403_50013"


async def test_a65_rev016_a_reset_that_the_library_repeats(
    wire: Wire, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The connection is reset after Discord accepted the message, before its answer arrives."""
    start = aiohttp.ClientResponse.start
    answers = 0

    async def reset(self: aiohttp.ClientResponse, connection: Any) -> aiohttp.ClientResponse:
        nonlocal answers
        answers += 1
        await start(self, connection)
        if answers == 1:
            raise ConnectionResetError(54, "reset by peer")  # a code discord.py repeats
        return self

    monkeypatch.setattr(aiohttp.ClientResponse, "start", reset)
    wire.server.script = ["accept", "refuse"]
    await wire.start()
    assert wire.server.requests == 2
    assert wire.server.accepted == 1
    assert wire.pauses == 0
    assert read(wire.path) == Record(announced=RELEASE)
