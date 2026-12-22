"""Local health report: a small JSON file, readable by the operator and the container healthcheck.

It contains no secrets and no Discord identifiers. A report that is missing, old or bad means
"unhealthy", which is a diagnosis only; fatal failures end the process instead.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

# The report is written every tick; several missed ones mean that the worker is stuck.
MAX_AGE_SECONDS = 60
# Discord reconnects take moments and short outages are normal.
GATEWAY_GRACE_SECONDS = 300


@dataclass(slots=True)
class Health:
    started_at: int
    updated_at: int = 0
    worker_at: int | None = None
    gateway_at: int | None = None
    database_ok: bool = False
    oldest_pending_warning_at: int | None = None
    notifications_configured: bool = False
    # The latest warnings were all refused (specification section 4.2).
    notifications_failing: bool = False
    dashboard_configured: bool = False
    dashboard_problem: str | None = None
    commands_registered: bool = False
    # disabled, active, intent_denied or missing_permissions; a degraded search is not unhealthy.
    direct_search: str = "disabled"
    last_backup_at: int | None = None
    backup_problem: str | None = None

    def write(self, path: Path, now: int) -> None:
        """Replace the report atomically. A failure is logged and never stops the worker."""
        self.updated_at = now
        partial = path.with_name(path.name + ".partial")
        try:
            partial.write_text(json.dumps(asdict(self), indent=1), encoding="utf-8")
            os.replace(partial, path)
        except OSError as error:
            log.warning("health report not written", extra={"error": type(error).__name__})


def problems(path: Path, now: int) -> list[str]:
    """Why the application is unhealthy; empty when it is healthy."""
    try:
        report: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        updated_at, started_at = int(report["updated_at"]), int(report["started_at"])
        worker_at, gateway_at = report["worker_at"], report["gateway_at"]
        database_ok = report["database_ok"]
    except (OSError, ValueError, KeyError, TypeError) as error:
        return [f"health report is not readable ({type(error).__name__})"]
    found = []
    if abs(now - updated_at) > MAX_AGE_SECONDS:
        found.append(f"health report is {now - updated_at} seconds old")
    if now - (worker_at or started_at) > MAX_AGE_SECONDS:
        found.append("the scheduler is not completing its work")
    if not database_ok:
        found.append("the database is not usable")
    if now - (gateway_at or started_at) > GATEWAY_GRACE_SECONDS:
        found.append("Discord has not been reachable for several minutes")
    if report.get("notifications_failing"):
        found.append("warnings are not being delivered; see the log for the reason")
    return found
