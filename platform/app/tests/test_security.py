"""Guards for what a crafted request or file could otherwise do."""

import io
import zipfile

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


def test_clearing_a_key_removes_it_from_the_file():
    ai.save_settings("openai", "m", "", "sk-secret")
    ai.save_settings("openai", "m", "", "")
    assert "sk-secret" not in (keystore.SECRETS_DIR / "secrets.json").read_text()
