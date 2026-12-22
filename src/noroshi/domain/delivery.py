"""What the diagnostic category of a failed request to Discord says about it.

The categories are made by the Discord adapter and the workers, and are stored with a warning:
`http_<status>_<code>`, `rate_limited`, `network_<error>`, `timeout`, `missing_permissions`,
`unexpected_<error>` and, for announcements, `unconfirmed_<category>`. This is the only place that
interprets them.
"""

from __future__ import annotations

from typing import Final

# This many warnings in a row that failed for good mean that notifications do not work.
SUSTAINED_FAILURES: Final = 3

_TEMPORARY: Final = ("network_", "timeout", "rate_limited", "http_429", "http_5")
_NEVER_SENT: Final = ("network_ClientConnector", "rate_limited", "http_4")


def is_temporary(category: str) -> bool:
    """Discord could not be reached or had a fault of its own; it may work again by itself.

    Everything else needs a correction, in Discord's settings or in the application, and counts
    as a refusal (specification section 4.2).
    """
    return category.startswith(_TEMPORARY)


def not_accepted(category: str) -> bool:
    """Whether Discord certainly did not act on this one request, so that repeating it is safe."""
    return category.startswith(_NEVER_SENT) and not category.startswith("http_408")
