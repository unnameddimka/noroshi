from __future__ import annotations

import discord
import pytest

from noroshi.application.model import Binding
from noroshi.application.ports import Alert, DeliveryError
from noroshi.discord_adapter import texts
from noroshi.discord_adapter.gateway import classify
from noroshi.discord_adapter.ids import ActionId, Verb, decode, encode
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


async def test_a16_alert_text_and_role_mention(bot: Bot) -> None:
    message_id = await bot.gateway.send_alert(alert())
    message = bot.discord.messages[message_id]
    assert message["content"] == (
        f"<@&{ROLE}>\n🔔 ボス出現予定のお知らせ\nボス：タラキン\n"
        f"出現予定：2026/12/17 13:00 JST\nサーバー：{SERVER}\n残り：約5分"
    )
    assert message["allowed_mentions"] == {"parse": [], "roles": [ROLE]}
    _, _, payload = bot.discord.requests[-1]
    assert payload["nonce"] == "noroshi-7"
    assert payload["enforce_nonce"] is True


async def test_a16_probable_label_and_recalculated_countdown(bot: Bot) -> None:
    late = alert(probable=True, now=jst("2026-12-17 12:59:10"))
    text = bot.discord.text(await bot.gateway.send_alert(late))
    assert f"出現予定：2026/12/17 13:00 JST — {texts.PROBABLE}" in text
    assert "残り：1分未満" in text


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
    control = ActionId(Verb.NOT_APPEARED, largest, Binding(99_999, largest // 10**6, 10**9, 10**9))
    assert len(encode(control)) <= 100
    assert decode(encode(control)) == control
