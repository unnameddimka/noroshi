"""Noroshi: a Discord bot that tracks game boss respawns."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("noroshi")
except PackageNotFoundError:  # running from a source tree that is not installed
    __version__ = "0+unknown"
