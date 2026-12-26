"""Guards for what a crafted request or file could otherwise do."""

import io
import zipfile

import pytest

import ai
import backup
import content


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
