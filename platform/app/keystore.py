"""Where API keys live: one file that only its owner can read, outside the database.

People copy, sync and back up `progress.db`, so a key must never be written to it.
The compose file keeps SECRETS_DIR in a Docker volume, not in the project folder.
The file is not encrypted: a key to decrypt it would have to sit next to it.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

import db

SECRETS_DIR = Path(os.environ.get("SECRETS_DIR", "/secrets"))


def _read() -> dict:
    try:
        data = json.loads((SECRETS_DIR / "secrets.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def get(name: str) -> dict:
    return _read().get(name) or {}


def put(name: str, value: dict) -> None:
    """Replace one entry. An empty value removes it."""
    data = _read()
    data.pop(name, None)
    if value:
        data[name] = value
    SECRETS_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
    SECRETS_DIR.chmod(0o700)
    # mkstemp makes the file 0600 from the start, and the rename means a crash cannot leave half a file.
    fd, temp = tempfile.mkstemp(dir=SECRETS_DIR)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, SECRETS_DIR / "secrets.json")
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise


def move_out_of_database() -> None:
    """Older versions kept keys in the settings table. Move them here and erase them there."""
    # Imported here because both modules use this one.
    import backup
    from ai import settings as ai_settings

    # Each key is saved here before it is erased there, so a crash in between loses nothing.
    moved = [ai_settings.move_key_to_keystore(), backup.move_secret_to_keystore()]
    if any(moved):
        db.compact()
