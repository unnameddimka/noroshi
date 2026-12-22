"""Observes every single HTTP request behind one call of the Discord library.

discord.py repeats a request by itself after some faults and reports only the last result. A
refusal at the end therefore does not prove that Discord did nothing: an earlier request may have
been carried out although its answer was lost.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

import aiohttp

# The results of the call that is being observed, as categories of noroshi.domain.delivery.
_results: ContextVar[list[str] | None] = ContextVar("observed_requests", default=None)


@contextmanager
def observed() -> Iterator[list[str]]:
    """Collect the result of each request that is made inside the block, in this task."""
    results: list[str] = []
    token = _results.set(results)
    try:
        yield results
    finally:
        _results.reset(token)


def trace() -> aiohttp.TraceConfig:
    """Has to be installed in the library's HTTP session."""

    async def answered(_: Any, __: Any, request: aiohttp.TraceRequestEndParams) -> None:
        if (results := _results.get()) is not None:
            results.append(f"http_{request.response.status}")

    async def failed(_: Any, __: Any, request: aiohttp.TraceRequestExceptionParams) -> None:
        if (results := _results.get()) is not None:
            results.append(f"network_{type(request.exception).__name__}")

    config = aiohttp.TraceConfig()
    config.on_request_end.append(answered)
    config.on_request_exception.append(failed)
    return config
