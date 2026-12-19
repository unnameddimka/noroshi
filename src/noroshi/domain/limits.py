"""Bounds shared by validation, configuration and arithmetic."""

from __future__ import annotations

from typing import Final

DEFAULT_DELAY_SECONDS: Final = 30
MAX_DELAY_SECONDS: Final = 86_400
MAX_RESPAWN_SECONDS: Final = 8_760 * 3_600  # one year
MAX_INITIAL_DELAY_SECONDS: Final = MAX_RESPAWN_SECONDS

# How far the private "next bosses" view looks ahead.
NEXT_WINDOW_SECONDS: Final = 2 * 3600
NOTICE_SECONDS: Final = 300
CONFIRMATION_SECONDS: Final = 120

MAX_NAME_LENGTH: Final = 80

# Accepted instants: 2000-01-01 00:00:00 JST up to, but not including, 3000-01-01 00:00:00 JST.
MIN_INSTANT: Final = 946_652_400
MAX_INSTANT: Final = 32_503_647_600
