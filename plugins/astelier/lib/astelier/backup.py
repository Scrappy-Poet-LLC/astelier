"""Copy a personal file aside before any script changes it."""

from __future__ import annotations

import shutil
from pathlib import Path

from . import paths


def backup(path: Path, stamp: str) -> Path | None:
    """Copy `path` to <personal folder>/backups/<stamp>/<path relative to home>.

    Returns the backup path, or None when there is nothing to back up. An
    existing backup for the same stamp is kept, so a second run within the
    same second cannot replace the original with already-changed content.
    """
    if not path.is_file():
        return None
    target = paths.astelier_dir() / "backups" / stamp / path.relative_to(paths.home())
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    return target
