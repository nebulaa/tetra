"""Where API keys live: one file that only its owner can read, outside the database.

People copy, sync and back up `progress.db`, so a key must never be written to it.
The compose file keeps SECRETS_DIR in a Docker volume, not in the project folder.
The file is not encrypted: a key to decrypt it would have to sit next to it.
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

import db

SECRETS_DIR = Path(os.environ.get("SECRETS_DIR", "/secrets"))
_ERASED_KEY = "keys_erased"
# Every entry shares one file, and requests can save two of them at once.
_lock = threading.Lock()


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
    with _lock:
        data = _read()
        data.pop(name, None)
        if value:
            data[name] = value
        _write(data)


def _write(data: dict) -> None:
    SECRETS_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
    SECRETS_DIR.chmod(0o700)
    # Written beside the real file and renamed, so a crash cannot leave half a file.
    # One fixed name, so what a crash does leave is removed by the next save.
    temp = SECRETS_DIR / "secrets.json.tmp"
    temp.unlink(missing_ok=True)
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, SECRETS_DIR / "secrets.json")
    except BaseException:
        temp.unlink(missing_ok=True)
        raise
    # The rename has to reach the disk before a migration erases the old copy.
    folder = os.open(SECRETS_DIR, os.O_RDONLY)
    try:
        os.fsync(folder)
    finally:
        os.close(folder)


def move_out_of_database() -> None:
    """Older versions kept keys in the settings table. Move them here and erase them there."""
    # Imported here because both modules use this one.
    import backup
    from ai import settings as ai_settings

    # Each key is saved here before it is erased there, so a crash in between loses nothing.
    moved = [ai_settings.move_key_to_keystore(), backup.move_secret_to_keystore()]
    # Recorded only once it worked, so a start that failed here is finished by the next one.
    if any(moved) or not db.get_setting(_ERASED_KEY):
        db.compact()
        db.set_setting(_ERASED_KEY, {"done": True})
