"""Locations the pack reads and writes. Tests point PACK_HOME at a temp home."""

from __future__ import annotations

import os
from pathlib import Path

from . import NAME


def home() -> Path:
    override = os.environ.get("PACK_HOME")
    return Path(override) if override else Path(os.environ["HOME"])


def pack_dir() -> Path:
    return home() / ".claude" / NAME


def user_settings() -> Path:
    return home() / ".claude" / "settings.json"
