"""Where API keys live: one file that only its owner can read, outside the database.

People copy, sync and back up `progress.db`, so a key must never be written to it.
The compose file keeps SECRETS_DIR in a Docker volume, not in the project folder.
The file is not encrypted: a key to decrypt it would have to sit next to it.
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
import time
from pathlib import Path

import db

SECRETS_DIR = Path(os.environ.get("SECRETS_DIR", "/secrets"))
# Every entry shares one file, and requests can save two of them at once.
_lock = threading.Lock()
_log = logging.getLogger("uvicorn.error")


def _read() -> dict | None:
    """None when there is a file that makes no sense."""
    try:
        data = json.loads((SECRETS_DIR / "secrets.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def get(name: str) -> dict:
    return (_read() or {}).get(name) or {}


def put(name: str, value: dict) -> None:
    """Replace one entry. An empty value removes it."""
    with _lock:
        data = _read()
        if data is None:
            # Kept for the person to look at. It may hold the only copy of another key.
            damaged = f"secrets.json.damaged-{time.time_ns()}"
            os.replace(SECRETS_DIR / "secrets.json", SECRETS_DIR / damaged)
            data = {}
            _log.warning("secrets.json could not be read. It was kept as %s, which may hold keys. Delete it once you have what you need.", damaged)
        if not value and name not in data:
            return  # nothing to remove, so no folder is needed either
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
    # The rewrite runs on every start: it is quick on a file this small, and one that failed is then always made up for.
    for step in (ai_settings.move_key_to_keystore, backup.move_secret_to_keystore, db.compact):
        try:
            step()
        except sqlite3.DatabaseError as exc:
            # A full disk, a busy file or a damaged one. The rest of the app may still work with it.
            # A keystore that cannot be written does stop the start: the next save could lose the key.
            _log.warning("API keys may still be readable in progress.db (%s). The next start tries to erase them again.", exc)
