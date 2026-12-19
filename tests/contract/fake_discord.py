"""A stand-in for Discord's REST API and gateway, driving the real discord.py library.

Interactions enter as raw gateway payloads and every answer is captured at the HTTP layer, so the
tests cover what is actually sent to Discord. No network access takes place.
"""

from __future__ import annotations

import asyncio
import itertools
import json
import re
from types import SimpleNamespace
from typing import Any

import discord
import pytest
from discord.webhook.async_ import AsyncWebhookAdapter

from noroshi.discord_adapter.client import NoroshiClient
from tests.support import ADMIN, ALIASES, CHANNEL, GUILD, PANEL_CHANNEL, PLAYER, ROLE

BOT = 9999
BOT_ROLE = 4002
EPHEMERAL = 64
COMPONENTS_V2 = 1 << 15
ALL = discord.Permissions.all().value
PLAYER_PERMISSIONS = discord.Permissions(view_channel=True, send_messages=True).value

type Json = dict[str, Any]


def user(user_id: int, name: str = "プレイヤー") -> Json:
    return {
        "id": str(user_id),
        "username": name,
        "discriminator": "0",
        "avatar": None,
        "global_name": None,
        "bot": user_id == BOT,
    }


def http_error(status: int, code: int = 0) -> discord.HTTPException:
    response: Any = SimpleNamespace(status=status, reason="test")
    kind = {403: discord.Forbidden, 404: discord.NotFound}.get(status, discord.HTTPException)
    return kind(response, {"code": code, "message": "test"})


class Answer:
    """What one person saw after one interaction."""

    def __init__(self) -> None:
        self.kinds: list[int] = []
        self.original: int | None = None
        self.modal: Json | None = None
        self.choices: list[Json] | None = None


class FakeDiscord:
    def __init__(self, client: NoroshiClient, monkeypatch: pytest.MonkeyPatch) -> None:
        self.client = client
        # An English client using the English command names.
        self.english = False
        self.messages: dict[int, Json] = {}
        self.requests: list[tuple[str, str, Json]] = []
        self.failures: list[tuple[str, str, Exception]] = []
        # Like `failures`, but Discord carries out the request before the answer is lost.
        self.lost: list[tuple[str, str, Exception]] = []
        self.commands: list[Json] = []
        self.ids = itertools.count(700_001)
        self._answers: dict[str, Answer] = {}
        # While set and not released, new channel messages wait: for races of sends.
        self.held_sends: asyncio.Event | None = None
        self.waiting_sends = 0
        # Requests (method, path pattern) that wait until their event is set.
        self.held: list[tuple[str, str, asyncio.Event]] = []
        self.waiting = 0
        monkeypatch.setattr(client.http, "request", self._bot_request)
        outer = self

        async def webhook(_: Any, route: Any, session: Any, **kwargs: Any) -> Any:
            return await outer._request(route, kwargs.get("payload") or {})

        monkeypatch.setattr(AsyncWebhookAdapter, "request", webhook)

    async def connect(
        self, *, role_mentionable: bool = True, manage_messages: bool = False
    ) -> None:
        await self.client._async_setup_hook()
        state: Any = self.client._connection
        state.user = discord.ClientUser(state=state, data=user(BOT, "noroshi"))  # type: ignore[arg-type]
        state.application_id = BOT
        state.parse_guild_create(
            guild(role_mentionable=role_mentionable, manage_messages=manage_messages)
        )
        self.client._ready.set()

    async def post(
        self,
        text: str,
        *,
        by: int = PLAYER,
        channel: int = PANEL_CHANNEL,
        settle: bool = True,
        **fields: Any,
    ) -> int:
        """A member writes a message, delivered as a gateway event; returns its ID.

        `fields` override parts of the raw message, for example `attachments` or `guild_id=None`
        for a direct message.
        """
        message_id = next(self.ids)
        data: Json = {
            "id": str(message_id),
            "channel_id": str(channel),
            "guild_id": str(GUILD),
            "author": user(by),
            "member": {
                "roles": [],
                "joined_at": "2026-01-01T00:00:00+00:00",
                "deaf": False,
                "mute": False,
                "flags": 0,
            },
            "content": text,
            "embeds": [],
            "components": [],
            "flags": 0,
            "timestamp": "2026-12-17T03:00:00+00:00",
            "edited_timestamp": None,
            "tts": False,
            "mention_everyone": False,
            "mentions": [],
            "mention_roles": [],
            "attachments": [],
            "pinned": False,
            "type": 0,
            **fields,
        }
        if data["guild_id"] is None:
            del data["guild_id"], data["member"]
        self.messages[message_id] = data
        before = asyncio.all_tasks()
        state: Any = self.client._connection
        state.parse_message_create(dict(data))
        while settle and (pending := asyncio.all_tasks() - before - {asyncio.current_task()}):
            await asyncio.wait(pending)
        return message_id

    # Outgoing traffic

    def fail(self, method: str, path: str, error: Exception, times: int = 1) -> None:
        """Make the next matching requests fail; `path` is a regular expression."""
        self.failures += [(method, path, error)] * times

    async def _bot_request(self, route: Any, *, form: Any = None, **kwargs: Any) -> Any:
        return await self._request(route, kwargs.get("json") or kwargs.get("params") or {})

    async def _request(self, route: Any, payload: Any) -> Any:
        path = route.url.removeprefix(route.BASE)
        self.requests.append((route.method, path, payload))
        for failure in self.failures:
            method, pattern, error = failure
            if method == route.method and re.fullmatch(pattern, path):
                self.failures.remove(failure)
                raise error
        await asyncio.sleep(0)
        if (
            self.held_sends is not None
            and route.method == "POST"
            and re.fullmatch(r"/channels/\d+/messages", path)
        ):
            self.waiting_sends += 1
            await self.held_sends.wait()
        for method, pattern, event in self.held:
            if method == route.method and re.fullmatch(pattern, path):
                self.waiting += 1
                await event.wait()
        result = self._handle(route.method, path, payload)
        for lost in self.lost:
            method, pattern, error = lost
            if method == route.method and re.fullmatch(pattern, path):
                self.lost.remove(lost)
                raise error
        return result

    def _handle(self, method: str, path: str, payload: Any) -> Any:
        if match := re.fullmatch(r"/interactions/(\d+)/(.+)/callback", path):
            return self._callback(int(match[1]), match[2], payload)
        if match := re.fullmatch(r"/webhooks/\d+/([^/]+)/messages/@original", path):
            answer = self._answers[match[1]]
            assert answer.original is not None, "there is no original response to edit"
            return self._edit(answer.original, payload)
        if match := re.fullmatch(r"/webhooks/\d+/([^/]+)", path):
            return self._store(self._channels[match[1]], payload)
        if match := re.fullmatch(r"/channels/(\d+)/messages/pins/(\d+)", path):
            self._existing(int(match[2]))["pinned"] = method == "PUT"
            return None
        if match := re.fullmatch(r"/channels/(\d+)/messages/(\d+)", path):
            message_id = int(match[2])
            self._existing(message_id)
            if method == "DELETE":
                del self.messages[message_id]
                return None
            if method == "GET":
                return dict(self.messages[message_id])
            assert method == "PATCH"
            return self._edit(message_id, payload)
        if match := re.fullmatch(r"/channels/(\d+)/messages(/pins)?", path):
            if method == "GET":
                return self._read(match[1], payload, pins=bool(match[2]))
            return self._store(int(match[1]), payload)
        if path.endswith(f"/guilds/{GUILD}/commands") and method == "PUT":
            self.commands = payload
            common = {"application_id": str(BOT), "guild_id": str(GUILD), "version": "1"}
            return [{"id": str(next(self.ids)), **common, **command} for command in payload]
        raise AssertionError(f"unexpected request {method} {path}")

    def _read(self, channel_id: str, params: Json, *, pins: bool) -> Any:
        """Newest first, as Discord returns them."""
        found = [
            dict(message)
            for _, message in sorted(self.messages.items(), reverse=True)
            if message["channel_id"] == channel_id and not message["flags"] & EPHEMERAL
        ]
        if pins:
            pinned = [message for message in found if message["pinned"]]
            items = [{"pinned_at": "2026-12-17T03:00:00+00:00", "message": m} for m in pinned]
            return {"items": items, "has_more": False}
        return found[: int(params.get("limit", 50))]

    _channels: dict[str, int]

    def _existing(self, message_id: int) -> Json:
        if message_id not in self.messages:
            raise http_error(404, 10008)
        return self.messages[message_id]

    def _store(self, channel_id: int, payload: Json) -> Json:
        message_id = next(self.ids)
        self.messages[message_id] = {
            "id": str(message_id),
            "channel_id": str(channel_id),
            "author": user(BOT, "noroshi"),
            "content": payload.get("content") or "",
            "embeds": payload.get("embeds") or [],
            "components": payload.get("components") or [],
            "flags": payload.get("flags") or 0,
            "allowed_mentions": payload.get("allowed_mentions"),
            "nonce": payload.get("nonce"),
            "timestamp": "2026-12-17T03:00:00+00:00",
            "edited_timestamp": None,
            "tts": False,
            "mention_everyone": False,
            "mentions": [],
            "mention_roles": [],
            "attachments": [],
            "pinned": False,
            "type": 0,
        }
        check_limits(self.messages[message_id])
        return dict(self.messages[message_id])

    def _edit(self, message_id: int, payload: Json) -> Json:
        message = self.messages[message_id]
        # A message can become a layout, but the flag can never be taken back.
        message["flags"] |= (payload.get("flags") or 0) & COMPONENTS_V2
        for key in ("content", "embeds", "components"):
            if key in payload:
                message[key] = payload[key] or ("" if key == "content" else [])
        check_limits(message)
        return dict(message)

    def _callback(self, interaction_id: int, token: str, payload: Json) -> Json:
        answer = self._answers[token]
        assert not answer.kinds, "an interaction was acknowledged twice"
        kind, data = payload["type"], payload.get("data") or {}
        answer.kinds.append(kind)
        result: Json = {"interaction": {"id": str(interaction_id), "type": 2}}
        if kind in (4, 5):
            message = self._store(self._channels[token], data)
            answer.original = int(message["id"])
            result["interaction"]["response_message_id"] = message["id"]
            result["resource"] = {"type": kind, "message": message}
        elif kind == 7:
            assert answer.original is not None
            result["resource"] = {"type": kind, "message": self._edit(answer.original, data)}
        elif kind == 8:
            answer.choices = data["choices"]
        elif kind == 9:
            answer.modal = data
        return result

    # Incoming interactions

    async def _interact(
        self,
        kind: int,
        data: Json,
        *,
        by: int,
        channel: int,
        message: Json | None = None,
        permissions: int | None = None,
        guild_id: int | None = GUILD,
        interaction_id: int | None = None,
    ) -> Answer:
        number = interaction_id or next(self.ids)
        token = f"token-{next(self.ids)}"
        answer = self._answers[token] = Answer()
        self._channels = {**getattr(self, "_channels", {}), token: channel}
        if message is not None and message["flags"] & EPHEMERAL:
            answer.original = int(message["id"])
        if permissions is None:
            permissions = ALL if by == ADMIN else PLAYER_PERMISSIONS
        payload: Json = {
            "id": str(number),
            "application_id": str(BOT),
            "type": kind,
            "token": token,
            "version": 1,
            "channel_id": str(channel),
            "channel": {"id": str(channel), "type": 0, "name": "c", "position": 0},
            "app_permissions": str(ALL),
            "locale": "en-US" if self.english else "ja",
            "entitlements": [],
            "authorizing_integration_owners": {},
            "attachment_size_limit": 1,
            "data": data,
        }
        if message is not None:
            payload["message"] = message
        if guild_id is None:
            payload["user"] = user(by)
            payload["channel"] = {"id": str(channel), "type": 1, "recipients": []}
        else:
            payload["guild_id"] = str(guild_id)
            payload["member"] = {
                "user": user(by),
                "roles": [],
                "joined_at": "2026-01-01T00:00:00+00:00",
                "deaf": False,
                "mute": False,
                "flags": 0,
                "permissions": str(permissions),
            }
        before = asyncio.all_tasks()
        state: Any = self.client._connection
        state.parse_interaction_create(payload)
        while pending := asyncio.all_tasks() - before - {asyncio.current_task()}:
            await asyncio.wait(pending)
        return answer

    async def command(
        self,
        name: str,
        *,
        by: int = PLAYER,
        channel: int = CHANNEL,
        focused: str | None = None,
        **kw: Any,
    ) -> Answer:
        """Run a slash command the way Discord sends it; options are passed as `options={...}`.

        Tests use the Japanese names. With `english` set, the English ones are sent instead.
        """
        options = kw.pop("options", {})
        if self.english:
            name, names = ALIASES[name]
            options = {names[key]: value for key, value in options.items()}
            focused = names[focused] if focused else None
        described = {
            option["name"]: option["type"]
            for command in self.commands
            if command["name"] == name
            for option in command.get("options", [])
        }
        resolved: Json = {"channels": {}, "roles": {}}
        entries = []
        for key, value in options.items():
            kind = described[key]
            if kind == 7:
                resolved["channels"][str(value)] = {
                    "id": str(value),
                    "name": "c",
                    "type": 0,
                    "position": 0,
                    "permissions": str(ALL),
                }
            elif kind == 8:
                roles = {role["id"]: role for role in guild()["roles"]}
                resolved["roles"][str(value)] = roles[str(value)]
            entry = {"name": key, "type": kind, "value": str(value) if kind in (7, 8) else value}
            entries.append(entry | ({"focused": True} if key == focused else {}))
        data = {
            "id": "1",
            "name": name,
            "type": 1,
            "guild_id": str(GUILD),
            "options": entries,
            "resolved": resolved,
        }
        return await self._interact(4 if focused else 2, data, by=by, channel=channel, **kw)

    async def click(self, message_id: int, label: str, *, by: int = PLAYER, **kw: Any) -> Answer:
        component = self.component(message_id, label)
        assert not component.get("disabled"), f"{label} is disabled"
        return await self.press(message_id, component["custom_id"], by=by, **kw)

    async def press(
        self,
        message_id: int,
        custom_id: str,
        *,
        by: int = PLAYER,
        values: list[str] | None = None,
        **kw: Any,
    ) -> Answer:
        message = dict(self.messages[message_id])
        data: Json = {"custom_id": custom_id, "component_type": 2 if values is None else 3}
        if values is not None:
            data["values"] = values
        channel = int(message["channel_id"])
        return await self._interact(3, data, by=by, channel=channel, message=message, **kw)

    async def select(self, message_id: int, boss: str, *, by: int = PLAYER, **kw: Any) -> Answer:
        menu = self.menu(message_id)
        value = next(option["value"] for option in menu["options"] if option["label"] == boss)
        return await self.press(message_id, menu["custom_id"], by=by, values=[value], **kw)

    async def submit(
        self, opened: Answer, text: str, message_id: int, *, by: int = PLAYER, **kw: Any
    ) -> Answer:
        """Send the dialog that `opened` contains, with one text field filled in."""
        assert opened.modal is not None, "no dialog was opened"
        field = opened.modal["components"][0]["components"][0]
        row = {"type": 4, "id": 2, "custom_id": field["custom_id"], "value": text}
        data = {
            "custom_id": opened.modal["custom_id"],
            "components": [{"type": 1, "id": 1, "components": [row]}],
        }
        message = dict(self.messages[message_id])
        channel = int(message["channel_id"])
        return await self._interact(5, data, by=by, channel=channel, message=message, **kw)

    # Looking at messages

    def components(self, message_id: int) -> list[Json]:
        """Menus and buttons that are not part of a boss's row."""
        rows = self.messages[message_id]["components"]
        return [c for row in rows if row["type"] == 1 for c in row["components"]]

    def rows(self, message_id: int) -> list[tuple[str, Json]]:
        """Text and button of every boss row of a layout."""
        rows = self.messages[message_id]["components"]
        return [
            (row["components"][0]["content"], row["accessory"]) for row in rows if row["type"] == 9
        ]

    async def operate(self, message_id: int, boss: str, *, by: int = PLAYER, **kw: Any) -> Answer:
        """Press the button in the row of one boss."""
        (button,) = [button for text, button in self.rows(message_id) if f"**{boss}**" in text]
        return await self.press(message_id, button["custom_id"], by=by, **kw)

    def labels(self, message_id: int) -> list[str]:
        return [c["label"] for c in self.components(message_id) if c["type"] == 2]

    def component(self, message_id: int, label: str) -> Json:
        return next(c for c in self.components(message_id) if c.get("label") == label)

    def menu(self, message_id: int) -> Json:
        return next(c for c in self.components(message_id) if c["type"] == 3)

    def text(self, message_id: int | None) -> str:
        """Everything readable in a message."""
        assert message_id is not None, "nothing was answered"
        message = self.messages[message_id]
        parts = [message["content"]]
        for embed in message["embeds"]:
            parts += [embed.get("title") or "", embed.get("description") or ""]
            parts += [f"{f['name']}\n{f['value']}" for f in embed.get("fields", [])]
            parts.append((embed.get("footer") or {}).get("text", ""))
        for component in message["components"]:
            if component["type"] == 10:
                parts.append(component["content"])
            elif component["type"] == 9:
                parts.append(component["components"][0]["content"])
        return "\n".join(part for part in parts if part)

    def private(self, answer: Answer) -> str:
        """The answer, which must have been visible to its user only."""
        assert answer.original is not None, "nothing was answered"
        assert self.messages[answer.original]["flags"] & EPHEMERAL, "the answer was public"
        return self.text(answer.original)

    def public(self, channel: int = CHANNEL) -> list[str]:
        """Texts of all messages everyone in a channel can see."""
        return [
            self.text(number)
            for number, message in self.messages.items()
            if message["channel_id"] == str(channel) and not message["flags"] & EPHEMERAL
        ]


def guild(*, role_mentionable: bool = True, manage_messages: bool = False) -> Json:
    def role(role_id: int, name: str, permissions: int, mentionable: bool) -> Json:
        return {
            "id": str(role_id),
            "name": name,
            "permissions": str(permissions),
            "mentionable": mentionable,
            "position": 0 if role_id == GUILD else 1,
            "color": 0,
            "colors": {"primary_color": 0, "secondary_color": None, "tertiary_color": None},
            "hoist": False,
            "managed": False,
            "flags": 0,
        }

    granted = discord.Permissions(
        view_channel=True, send_messages=True, embed_links=True, read_message_history=True
    )
    granted.pin_messages = True
    granted.manage_messages = manage_messages
    everyone = discord.Permissions(view_channel=True)

    def channel(channel_id: int) -> Json:
        return {
            "id": str(channel_id),
            "type": 0,
            "name": f"c{channel_id}",
            "position": 0,
            "permission_overwrites": [],
            "nsfw": False,
            "parent_id": None,
        }

    return {
        "id": str(GUILD),
        "unavailable": False,
        "name": "テスト",
        "owner_id": str(ADMIN),
        "roles": [
            role(GUILD, "@everyone", everyone.value, False),
            role(ROLE, "通知", 0, role_mentionable),
            role(BOT_ROLE, "noroshi", granted.value, False),
        ],
        "channels": [channel(CHANNEL), channel(PANEL_CHANNEL)],
        "members": [
            {
                "user": user(BOT, "noroshi"),
                "roles": [str(BOT_ROLE)],
                "joined_at": "2026-01-01T00:00:00+00:00",
                "deaf": False,
                "mute": False,
                "flags": 0,
            }
        ],
        "member_count": 1,
        "emojis": [],
        "features": [],
        "threads": [],
        "voice_states": [],
        "presences": [],
        "stage_instances": [],
        "guild_scheduled_events": [],
        "verification_level": 0,
        "default_message_notifications": 0,
        "explicit_content_filter": 0,
        "mfa_level": 0,
        "nsfw_level": 0,
        "premium_tier": 0,
        "preferred_locale": "ja",
        "system_channel_flags": 0,
        "afk_timeout": 60,
    }


def check_limits(message: Json) -> None:
    """Reject what Discord would reject."""
    json.dumps(message)
    if message["flags"] & COMPONENTS_V2:
        check_layout(message)
        return
    assert all(row["type"] == 1 for row in message["components"]), "layout without its flag"
    assert len(message["content"]) <= 2000
    total = 0
    for embed in message["embeds"]:
        title, description = embed.get("title") or "", embed.get("description") or ""
        footer = (embed.get("footer") or {}).get("text", "")
        assert len(title) <= 256
        assert len(description) <= 4096
        assert len(footer) <= 2048
        total += len(title) + len(description) + len(footer)
        for field in embed.get("fields", []):
            assert 0 < len(field["name"]) <= 256
            assert 0 < len(field["value"]) <= 1024
            total += len(field["name"]) + len(field["value"])
    assert total <= 6000
    assert len(message["components"]) <= 5
    check_rows(message["components"], [])


def check_layout(message: Json) -> None:
    """Components V2: no content or embeds, 40 components in all and 4000 characters of text."""
    assert not message["content"]
    assert not message["embeds"]
    count = characters = 0
    ids: list[str] = []
    for item in message["components"]:
        count += 1
        texts = [item] if item["type"] == 10 else []
        if item["type"] == 9:
            texts = item["components"]
            assert 1 <= len(texts) <= 3
            button = item["accessory"]
            assert 1 <= len(button["label"]) <= 80
            assert len(button["custom_id"]) <= 100
            ids.append(button["custom_id"])
            count += len(texts) + 1
        elif item["type"] == 1:
            count += len(item["components"])
        for text in texts:
            assert text["type"] == 10
            assert text["content"]
            characters += len(text["content"])
    assert 1 <= count <= 40
    assert characters <= 4000
    check_rows([item for item in message["components"] if item["type"] == 1], ids)


def check_rows(rows: list[Json], ids: list[str]) -> None:
    for row in rows:
        assert 1 <= len(row["components"]) <= 5
        for component in row["components"]:
            ids.append(component["custom_id"])
            assert len(component["custom_id"]) <= 100
            if component["type"] == 3:
                assert len(row["components"]) == 1
                assert len(component["placeholder"]) <= 150
                assert 1 <= len(component["options"]) <= 25
                values = [option["value"] for option in component["options"]]
                assert len(set(values)) == len(values)
                for option in component["options"]:
                    assert 1 <= len(option["label"]) <= 100
                    assert len(option.get("description") or "") <= 100
            else:
                assert 1 <= len(component["label"]) <= 80
    assert len(set(ids)) == len(ids), "component identifiers must be unique"
