"""Progress archives: export, restore, and automatic backup.

An archive is a zip holding `progress.json`. It contains Progress only: no API
keys, no model weights, no curriculum.

Automatic backup writes the archive to BACKUP_DIR, which the compose file maps to
a folder on the host. Point that folder at Dropbox, Drive, iCloud or Syncthing and
the backup is in the cloud with no account on our side. Optionally the same
archive is uploaded to any S3-compatible bucket.
"""

from __future__ import annotations

import asyncio
import io
import json
import os
import sqlite3
import zipfile
from pathlib import Path

import db
import keystore

BACKUP_DIR = Path(os.environ.get("BACKUP_DIR", "/backups"))
ARCHIVE_VERSION = 2
DEFAULT_KEEP = 10
# Far more than one learner makes. Stops a small zip from unpacking into all the memory.
MAX_PROGRESS_BYTES = 64 * 1024 * 1024

_SETTINGS_KEY = "backup"
_STATUS_KEY = "backup_status"
_S3_FIELDS = ("endpoint_url", "region", "bucket", "prefix", "access_key")

# v1 archives used these keys for the same tables.
_V1_TABLES = {"quiz": "quiz_answers", "practice": "practice_sessions", "notes": "project_notes", "checklist": "checklist"}


class ArchiveError(ValueError):
    pass


def make_archive() -> bytes:
    payload = {"version": ARCHIVE_VERSION, "exported_at": db.now().isoformat(), "progress": db.dump_progress()}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("progress.json", json.dumps(payload, indent=2))
    return buf.getvalue()


def restore_archive(blob: bytes) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as zf:
            if zf.getinfo("progress.json").file_size > MAX_PROGRESS_BYTES:
                raise ArchiveError("This archive is too large to be a Tetra progress archive.")
            data = json.loads(zf.read("progress.json"))
    except ArchiveError:
        raise
    except (zipfile.BadZipFile, KeyError, ValueError) as exc:
        raise ArchiveError("Not a Tetra progress archive.") from exc
    if not isinstance(data, dict):
        raise ArchiveError("Not a Tetra progress archive.")
    if "progress" in data:
        progress = data["progress"]
    else:
        progress = {table: data.get(key, []) for key, table in _V1_TABLES.items()}
    try:
        db.replace_progress(progress)
    except (AttributeError, TypeError, sqlite3.Error) as exc:
        # The restore is one transaction, so nothing was changed.
        raise ArchiveError("This archive is damaged. Your progress was not changed.") from exc


def load_settings() -> dict:
    saved = db.get_setting(_SETTINGS_KEY) or {}
    s3 = saved.get("s3") or {}
    return {
        "local": saved.get("local", True),
        "keep": int(saved.get("keep", DEFAULT_KEEP)),
        "s3": {
            "enabled": bool(s3.get("enabled", False)),
            **{field: s3.get(field, "") for field in _S3_FIELDS},
            "secret_key": keystore.get(_SETTINGS_KEY).get("secret_key", ""),
        },
    }


def save_settings(local: bool, keep: int, s3: dict) -> None:
    """`secret_key=None` keeps the stored secret."""
    secret = s3.get("secret_key")
    previous = keystore.get(_SETTINGS_KEY)
    if secret is not None:
        secret = str(secret).strip()
        keystore.put(_SETTINGS_KEY, {"secret_key": secret} if secret else {})
    try:
        db.set_setting(
            _SETTINGS_KEY,
            {
                "local": bool(local),
                "keep": max(1, int(keep)),
                "s3": {
                    "enabled": bool(s3.get("enabled", False)),
                    **{field: str(s3.get(field, "")).strip() for field in _S3_FIELDS},
                },
            },
        )
    except BaseException:
        keystore.put(_SETTINGS_KEY, previous)  # the old settings still stand, so their secret must too
        raise


def move_secret_to_keystore() -> bool:
    """For a database from before the keystore. True if it had a place for a secret."""
    saved = db.get_setting(_SETTINGS_KEY) or {}
    if "secret_key" not in (saved.get("s3") or {}):
        return False
    if secret := saved["s3"].pop("secret_key"):
        keystore.put(_SETTINGS_KEY, {"secret_key": secret})
    db.set_setting(_SETTINGS_KEY, saved)
    return True


def public_settings() -> dict:
    settings = load_settings()
    secret = settings["s3"].pop("secret_key")
    settings["s3"]["has_secret"] = bool(secret)
    settings["folder"] = os.environ.get("BACKUP_HOST_DIR", "./backups")
    settings["status"] = db.get_setting(_STATUS_KEY) or {}
    return settings


def _write_local(blob: bytes, name: str, keep: int) -> None:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    (BACKUP_DIR / name).write_bytes(blob)
    archives = sorted(BACKUP_DIR.glob("tetra-progress-*.zip"))
    for old in archives[:-keep]:
        old.unlink()


def _upload_s3(blob: bytes, name: str, s3: dict) -> None:
    import boto3

    client = boto3.client(
        "s3",
        endpoint_url=s3["endpoint_url"] or None,
        region_name=s3["region"] or None,
        aws_access_key_id=s3["access_key"] or None,
        aws_secret_access_key=s3["secret_key"] or None,
    )
    prefix = s3["prefix"].strip("/")
    key = f"{prefix}/{name}" if prefix else name
    client.put_object(Bucket=s3["bucket"], Key=key, Body=blob, ContentType="application/zip", ServerSideEncryption="AES256")


async def run() -> dict:
    """Back up now to every enabled destination. Returns the status that is also stored."""
    settings = load_settings()
    stamp = db.now().strftime("%Y%m%dT%H%M%SZ")
    name = f"tetra-progress-{stamp}.zip"
    blob = make_archive()
    status = dict(db.get_setting(_STATUS_KEY) or {})
    status["errors"] = []

    if settings["local"]:
        try:
            await asyncio.to_thread(_write_local, blob, name, settings["keep"])
            status["local_at"] = db.now().isoformat()
        except OSError as exc:
            status["errors"].append(f"Folder backup failed: {exc}")
    if settings["s3"]["enabled"]:
        if not settings["s3"]["bucket"]:
            status["errors"].append("S3 backup is on but no bucket is set.")
        else:
            try:
                await asyncio.to_thread(_upload_s3, blob, name, settings["s3"])
                status["s3_at"] = db.now().isoformat()
            except Exception as exc:  # boto3 raises many unrelated types; the message goes to the Settings page
                status["errors"].append(f"S3 backup failed: {exc}")
    db.set_setting(_STATUS_KEY, status)
    return status
