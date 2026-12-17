"""Operator command line."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Mapping, Sequence

from noroshi.runtime.config import ConfigError, load_config, read_token

EXIT_OK = 0
EXIT_FAILURE = 1
EXIT_CONFIG = 2


def _check_config(env: Mapping[str, str]) -> int:
    read_token(load_config(env).token_file)
    print("configuration is valid")
    return EXIT_OK


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="noroshi")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check-config", help="validate settings without connecting to Discord")
    return parser


def main(argv: Sequence[str] | None = None, env: Mapping[str, str] | None = None) -> int:
    _parser().parse_args(argv)
    try:
        return _check_config(os.environ if env is None else env)
    except ConfigError as error:
        print(f"configuration error: {error}", file=sys.stderr)
        return EXIT_CONFIG
