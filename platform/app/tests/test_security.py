"""Guards for what a crafted request or file could otherwise do."""

import io
import json
import os
import sqlite3
import subprocess
import sys
import threading
import zipfile
from pathlib import Path

import pytest

import ai
import backup
import content
import db
import keystore


def test_a_stored_key_is_dropped_when_the_address_changes():
    ai.save_settings("openai", "m", "", "sk-secret")
    ai.save_settings("openai", "other-model", "https://api.openai.com/v1/", None)
    assert ai.load_settings()["api_key"] == "sk-secret", "the same address, written out"
    ai.save_settings("openai", "m", "https://elsewhere.example/v1", None)
    assert ai.load_settings()["api_key"] == ""


@pytest.mark.parametrize("url", ["javascript:alert(1)", "//evil.example", "/\\evil.example", "data:text/html,x"])
def test_a_lesson_cannot_carry_a_link_that_runs_or_leaves_quietly(url):
    meta = {"title": "t", "summary": "s", "resources": [{"title": "r", "url": url}]}
    with pytest.raises(content.ContentError, match="resource url"):
        content.build_topic(meta, "body", "new", content.WORKSHOP, "lesson")


def test_an_archive_that_unpacks_too_large_is_refused(monkeypatch):
    monkeypatch.setattr(backup, "MAX_PROGRESS_BYTES", 10)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("progress.json", '{"progress": {}}')
    with pytest.raises(backup.ArchiveError, match="too large"):
        backup.restore_archive(buf.getvalue())


def test_claude_with_no_key_is_an_explained_error_not_a_crash():
    with pytest.raises(ai.AIError, match="Add an Anthropic API key"):
        ai.build_provider(ai.load_settings())


def _database_bytes() -> bytes:
    return b"".join(p.read_bytes() for p in db.DATA_DIR.iterdir())


def test_keys_are_never_written_to_the_database():
    ai.save_settings("openai", "m", "", "sk-secret")
    backup.save_settings(True, 5, {"enabled": True, "bucket": "b", "secret_key": "s3-secret"})
    assert ai.load_settings()["api_key"] == "sk-secret"
    assert backup.load_settings()["s3"]["secret_key"] == "s3-secret"
    assert b"sk-secret" not in _database_bytes() and b"s3-secret" not in _database_bytes()


def test_only_the_owner_can_read_the_key_file():
    ai.save_settings("openai", "m", "", "sk-secret")
    assert keystore.SECRETS_DIR.stat().st_mode & 0o777 == 0o700
    assert [(p.name, p.stat().st_mode & 0o777) for p in keystore.SECRETS_DIR.iterdir()] == [("secrets.json", 0o600)]


def test_keys_in_an_old_database_are_moved_out_and_erased():
    # An earlier key, replaced but still in the file's free pages.
    with db._conn() as conn:
        conn.execute("PRAGMA secure_delete = OFF")
        conn.execute("INSERT INTO settings VALUES ('old', ?)", ("sk-replaced" * 1000,))
        conn.execute("DELETE FROM settings WHERE key = 'old'")
    db.set_setting("ai", {"provider": "google", "model": "g", "base_url": "", "api_key": "sk-old", "expires_at": ""})
    db.set_setting("backup", {"local": True, "keep": 3, "s3": {"enabled": True, "bucket": "b", "secret_key": "s3-old"}})
    assert b"sk-replaced" in _database_bytes() and b"sk-old" in _database_bytes()

    keystore.move_out_of_database()
    keystore.move_out_of_database()  # every later start

    assert (ai.load_settings()["model"], ai.load_settings()["api_key"]) == ("g", "sk-old")
    assert (backup.load_settings()["keep"], backup.load_settings()["s3"]["secret_key"]) == (3, "s3-old")
    for secret in (b"sk-replaced", b"sk-old", b"s3-old"):
        assert secret not in _database_bytes()


def test_a_swapped_database_cannot_send_the_key_elsewhere():
    ai.save_settings("custom", "m", "https://mine.example/v1", "sk-secret")
    db.set_setting("ai", {"provider": "custom", "model": "m", "base_url": "https://elsewhere.example/v1"})
    assert ai.load_settings()["api_key"] == ""


def test_an_old_database_put_back_does_not_replace_a_newer_key():
    ai.save_settings("openai", "m", "", "sk-new")
    db.set_setting("ai", {"provider": "openai", "model": "m", "base_url": "", "api_key": "sk-replaced"})
    keystore.move_out_of_database()
    assert ai.load_settings()["api_key"] == "sk-new"
    assert b"sk-replaced" not in _database_bytes()


def test_clearing_a_key_removes_it_from_the_file():
    ai.save_settings("openai", "m", "", "sk-secret")
    ai.save_settings("openai", "m", "", "")
    assert "sk-secret" not in (keystore.SECRETS_DIR / "secrets.json").read_text()


def test_an_erase_that_failed_is_finished_on_the_next_start(monkeypatch):
    db.set_setting("ai", {"provider": "google", "model": "g", "base_url": "", "api_key": "sk-old"})
    compact, calls = db.compact, []

    def fails():
        raise sqlite3.OperationalError("disk full")

    monkeypatch.setattr(db, "compact", fails)
    keystore.move_out_of_database()  # a full disk must not stop the app from starting
    assert ai.load_settings()["api_key"] == "sk-old"
    monkeypatch.setattr(db, "compact", lambda: (calls.append(1), compact()))
    keystore.move_out_of_database()
    assert calls == [1]
    assert ai.load_settings()["api_key"] == "sk-old"


def test_a_busy_database_does_not_stop_the_start_or_lose_a_key(monkeypatch):
    db.set_setting("ai", {"provider": "google", "model": "g", "base_url": "", "api_key": "sk-old"})
    db.set_setting("backup", {"s3": {"enabled": True, "bucket": "b", "secret_key": "s3-old"}})

    def busy():
        conn = sqlite3.connect(db.DATA_DIR / "progress.db", timeout=0)
        conn.row_factory = sqlite3.Row
        return conn

    other = sqlite3.connect(db.DATA_DIR / "progress.db")
    other.execute("BEGIN IMMEDIATE")
    with monkeypatch.context() as m:
        m.setattr(db, "_conn", busy)
        keystore.move_out_of_database()
    other.close()
    assert ai.load_settings()["api_key"] == "sk-old"
    assert backup.load_settings()["s3"]["secret_key"] == "s3-old"
    assert b"sk-old" in _database_bytes(), "nothing could be erased yet"
    keystore.move_out_of_database()
    assert b"sk-old" not in _database_bytes() and b"s3-old" not in _database_bytes()


def test_a_damaged_database_does_not_stop_the_start(monkeypatch):
    def malformed():
        raise sqlite3.DatabaseError("database disk image is malformed")

    monkeypatch.setattr(db, "compact", malformed)
    keystore.move_out_of_database()


def test_saving_two_secrets_at_once_keeps_both():
    for n in range(50):
        gate = threading.Barrier(2)
        threads = [threading.Thread(target=lambda name=name: (gate.wait(), keystore.put(name, {"v": n}))) for name in ("ai", "backup")]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert (keystore.get("ai"), keystore.get("backup")) == ({"v": n}, {"v": n})


def test_a_save_the_database_refuses_keeps_the_old_key(monkeypatch):
    ai.save_settings("openai", "m", "", "sk-old")

    def refuses(key, value):
        raise sqlite3.OperationalError("database is locked")

    with monkeypatch.context() as m:
        m.setattr(db, "set_setting", refuses)
        with pytest.raises(sqlite3.OperationalError):
            ai.save_settings("google", "g", "", "sk-new")
    assert ai.load_settings()["api_key"] == "sk-old"


def test_an_s3_save_the_database_refuses_keeps_the_old_secret(monkeypatch):
    backup.save_settings(True, 5, {"bucket": "b", "secret_key": "old"})

    def refuses(key, value):
        raise sqlite3.OperationalError("database is locked")

    with monkeypatch.context() as m:
        m.setattr(db, "set_setting", refuses)
        with pytest.raises(sqlite3.OperationalError):
            backup.save_settings(True, 5, {"bucket": "other", "secret_key": "new"})
    assert backup.load_settings()["s3"]["secret_key"] == "old"


def test_a_damaged_file_is_set_aside_and_not_overwritten():
    keystore.put("ai", {"api_key": "sk-only-copy"})
    file = keystore.SECRETS_DIR / "secrets.json"
    file.write_text(file.read_text() + "}")
    assert keystore.get("ai") == {}
    keystore.put("backup", {"secret_key": "s"})
    (kept,) = keystore.SECRETS_DIR.glob("secrets.json.damaged-*")
    assert "sk-only-copy" in kept.read_text()
    assert keystore.get("backup") == {"secret_key": "s"}


def test_settings_without_a_key_need_no_keystore():
    ai.save_settings("mock", "", "", "")
    assert not keystore.SECRETS_DIR.exists()


def test_starting_the_app_moves_the_keys(tmp_path):
    db.set_setting("ai", {"provider": "openai", "model": "m", "base_url": "", "api_key": "sk-old"})
    env = {**os.environ, "DATA_DIR": str(db.DATA_DIR), "SECRETS_DIR": str(tmp_path / "started")}
    subprocess.run([sys.executable, "-c", "import main"], cwd=Path(__file__).parent.parent, env=env, check=True, timeout=60)
    assert b"sk-old" not in _database_bytes()
    assert json.loads((tmp_path / "started" / "secrets.json").read_text())["ai"]["api_key"] == "sk-old"
