"""Entry point: `python -m noroshi <command>`."""

from __future__ import annotations

import sys

from noroshi.runtime.cli import main

if __name__ == "__main__":
    sys.exit(main())
