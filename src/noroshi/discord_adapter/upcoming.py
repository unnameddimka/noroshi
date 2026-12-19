"""The row buttons of the upcoming-boss list, which have no time limit of their own.

A button carries everything it needs: who may use it, the boss, the occurrence that was shown and
the record as it was then. Nothing is stored for it, so it works for as long as Discord delivers
it, also after a restart. It only leads to a fresh card: what may still be reported is decided by
the current state, never by the button.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import struct
from dataclasses import astuple, dataclass

from noroshi.application.model import Binding, BossView
from noroshi.discord_adapter.ids import VERSION, UpcomingRowId

_FIELDS = struct.Struct(">6Q")
_MAC_BYTES = 16
_KEY_PURPOSE = b"noroshi upcoming-boss row key"


@dataclass(frozen=True, slots=True)
class UpcomingRow:
    user_id: int
    binding: Binding
    # Tells an occurrence from a later one that got the same number after a backup was restored.
    expected_at: int


def row_key(token: str) -> bytes:
    """The key for the buttons, derived from the bot token, which cannot be found from it."""
    return hmac.digest(token.encode(), _KEY_PURPOSE, hashlib.sha256)


class UpcomingRows:
    def __init__(self, key: bytes, guild_id: int) -> None:
        self._key = key
        self._context = f"{VERSION}:next:{guild_id}:".encode()

    def seal(self, user_id: int, boss: BossView) -> UpcomingRowId:
        if boss.expected_at is None:
            raise ValueError("an upcoming boss has an estimate")
        fields = _FIELDS.pack(user_id, *astuple(boss.binding), boss.expected_at)
        sealed = base64.urlsafe_b64encode(fields + self._mac(fields))
        return UpcomingRowId(sealed.rstrip(b"=").decode())

    def open(self, control: UpcomingRowId) -> UpcomingRow | None:
        """What the button was made for; None if this bot did not make it for this server."""
        try:
            sealed = base64.urlsafe_b64decode(control.sealed + "==")
        except (binascii.Error, ValueError):
            return None
        fields, mac = sealed[: _FIELDS.size], sealed[_FIELDS.size :]
        if len(fields) != _FIELDS.size or not hmac.compare_digest(mac, self._mac(fields)):
            return None
        user_id, boss_id, occurrence_id, revision, human_revision, expected_at = _FIELDS.unpack(
            fields
        )
        binding = Binding(boss_id, occurrence_id, revision, human_revision)
        return UpcomingRow(user_id, binding, expected_at)

    def _mac(self, fields: bytes) -> bytes:
        return hmac.digest(self._key, self._context + fields, hashlib.sha256)[:_MAC_BYTES]
