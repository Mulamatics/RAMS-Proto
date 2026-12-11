"""Read MAPILLARY_TOKEN from the environment, or from .env without a shell.

The token has '|' in it, so `source .env` breaks it; parse the file instead.
Never print or log the token.
"""
from __future__ import annotations

import os

from rams.rules import RULES_DIR


def mapillary_token() -> str:
    tok = os.environ.get("MAPILLARY_TOKEN")
    if not tok:
        env = RULES_DIR.parent / ".env"
        if env.exists():
            for line in env.read_text().splitlines():
                k, _, v = line.partition("=")
                if k.strip() == "MAPILLARY_TOKEN":
                    tok = v.strip().strip("'\"")
    if not tok:
        raise SystemExit("MAPILLARY_TOKEN is not set (env or .env)")
    return tok
