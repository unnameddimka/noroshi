"""Structured JSON logging with secret redaction."""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any, TextIO

_STANDARD = frozenset(vars(logging.makeLogRecord({}))) | {"message", "asctime", "taskName"}
REDACTED = "[redacted]"


class JsonFormatter(logging.Formatter):
    """One JSON object per line. Registered secrets are removed from the whole line."""

    def __init__(self) -> None:
        super().__init__()
        self._secrets: set[str] = set()

    def redact(self, secret: str) -> None:
        if secret:
            self._secrets.add(secret)

    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        entry.update({k: v for k, v in vars(record).items() if k not in _STANDARD})
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        line = json.dumps(entry, ensure_ascii=False, default=str)
        for secret in self._secrets:
            line = line.replace(secret, REDACTED)
        return line


def configure_logging(level: str, stream: TextIO | None = None) -> JsonFormatter:
    """Route all logging to one JSON stream and return the formatter for redaction."""
    formatter = JsonFormatter()
    handler = logging.StreamHandler(stream or sys.stdout)
    handler.setFormatter(formatter)
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)
    # The library logs payloads at DEBUG; keep those out even when debugging Noroshi.
    logging.getLogger("discord").setLevel(max(logging.getLevelName(level), logging.INFO))
    return formatter
