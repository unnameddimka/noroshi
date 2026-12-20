from __future__ import annotations

import discord
import pytest

from noroshi.application.model import Binding
from noroshi.application.ports import Alert, DeliveryError
from noroshi.discord_adapter import texts
from noroshi.discord_adapter.gateway import classify
from noroshi.discord_adapter.ids import ActionId, Verb, decode, encode
from noroshi.domain.limits import MAX_INSTANT
from noroshi.storage.repository import new_occurrence_id
from tests.contract.conftest import Bot
from tests.contract.fake_discord import http_error
from tests.support import CHANNEL, GUILD, ROLE, SERVER, jst


def alert(**changes: object) -> Alert:
    values: dict[str, object] = {
        "cycle_id": 7,
        "boss_name": "タラキン",
        "server_label": SERVER,
        "expected_at": jst("2026-12-17 13:00"),
        "probable": False,
        "channel_id": CHANNEL,
        "role_id": ROLE,
        "now": jst("2026-12-17 12:55:03"),
    }
    return Alert(**{**values, **changes})  # type: ignore[arg-type]


async def test_a16_a60_alert_text_and_role_mention(bot: Bot) -> None:
    message_id = await bot.gateway.send_alert(alert())
    message = bot.discord.messages[message_id]
    assert message["content"] == (
        f"🔔 タラキン — あと約5分\n出現予定：2026/12/17 13:00 JST\nサーバー：{SERVER}\n<@&{ROLE}>"
    )
    assert message["allowed_mentions"] == {"parse": [], "roles": [ROLE]}
    _, _, payload = bot.discord.requests[-1]
    assert payload["nonce"] == "noroshi-7"
    assert payload["enforce_nonce"] is True


@pytest.mark.parametrize(
    ("changes", "first"),
    [
        ({"probability": 100}, "🔔 タラキン — あと約5分 (100%)"),
        ({"probability": 0}, "🔔 タラキン — あと約5分 (0%)"),
        ({"probable": True}, "🔔 タラキン — あと約5分 ※"),
        ({"probable": True, "probability": 33}, "🔔 タラキン — あと約5分 (33%) ※"),
        ({"now": jst("2026-12-17 12:57:40")}, "🔔 タラキン — あと約2分"),
        ({"now": jst("2026-12-17 12:59:10"), "probable": True}, "🔔 タラキン — あと1分未満 ※"),
    ],
)
async def test_a60_first_line_is_enough_for_a_preview(
    bot: Bot, changes: dict[str, object], first: str
) -> None:
    content = bot.discord.messages[await bot.gateway.send_alert(alert(**changes))]["content"]
    lines = content.splitlines()
    assert lines[0] == first
    # The certainty of the time is explained in the same message, whatever the probability is.
    assert (texts.LEGEND in lines) == ("probable" in changes)
    assert "出現予定：2026/12/17 13:00 JST" in lines


@pytest.mark.parametrize("role_id", [None, 4999, GUILD])
async def test_a17_alert_without_a_usable_role_mentions_nobody(
    bot: Bot, role_id: int | None
) -> None:
    message = bot.discord.messages[await bot.gateway.send_alert(alert(role_id=role_id))]
    assert "<@&" not in message["content"]
    assert message["allowed_mentions"] == {"parse": []}


async def test_a17_unmentionable_role_is_left_out(bot: Bot) -> None:
    guild = bot.client.get_guild(GUILD)
    assert guild is not None
    role = guild.get_role(ROLE)
    assert role is not None
    role.mentionable = False
    message = bot.discord.messages[await bot.gateway.send_alert(alert())]
    assert "<@&" not in message["content"]


async def test_a23_alert_neutralizes_hostile_names(bot: Bot) -> None:
    text = bot.discord.text(await bot.gateway.send_alert(alert(boss_name="@everyone **x**")))
    assert "@everyone" not in text
    assert r"\*\*x\*\*" in text


@pytest.mark.parametrize(
    ("error", "transient"),
    [
        (http_error(503), True),
        (http_error(429), True),
        (http_error(403, 50013), False),
        (http_error(404, 10003), False),
        (TimeoutError(), True),
        (ConnectionResetError(), True),
        (ValueError("bug"), False),
    ],
)
async def test_a19_failures_are_classified(bot: Bot, error: Exception, transient: bool) -> None:
    bot.discord.fail("POST", "/channels/.*", error)
    with pytest.raises(DeliveryError) as caught:
        await bot.gateway.send_alert(alert())
    assert caught.value.transient is transient
    assert "bug" not in caught.value.category


def test_a19_long_rate_limit_is_passed_on() -> None:
    failure = classify(discord.RateLimited(99.5))
    assert (failure.transient, failure.retry_after) == (True, 99.5)


@pytest.mark.parametrize(("status", "transient"), [(503, True), (403, False)])
async def test_a42_deletion_reports_failures_and_accepts_missing_messages(
    bot: Bot, status: int, transient: bool
) -> None:
    message_id = await bot.gateway.send_alert(alert())
    bot.discord.fail("DELETE", ".*", http_error(status))
    with pytest.raises(DeliveryError) as caught:
        await bot.gateway.delete_own_message(CHANNEL, message_id)
    assert caught.value.transient is transient
    await bot.gateway.delete_own_message(CHANNEL, message_id)
    assert message_id not in bot.discord.messages
    await bot.gateway.delete_own_message(CHANNEL, message_id)  # already gone


def test_largest_identifiers_fit_and_round_trip() -> None:
    largest = 2**63 - 1
    occurrence = new_occurrence_id(2**33 - 2, 0)  # the year 2242
    assert 2**62 < occurrence <= largest
    for expected_at in (None, MAX_INSTANT):
        binding = Binding(99_999, occurrence, 10**9, 10**9, expected_at)
        control = ActionId(Verb.NOT_APPEARED, largest, binding)
        assert len(encode(control)) <= 100
        assert decode(encode(control)) == control
