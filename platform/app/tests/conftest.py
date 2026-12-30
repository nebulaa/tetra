import os
import sys
import tempfile
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP_DIR))
# db, backup and keystore read these at import; point them away from real data before anything imports them.
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="tetra-test-data-")
os.environ["SECRETS_DIR"] = tempfile.mkdtemp(prefix="tetra-test-secrets-")
os.environ["BACKUP_DIR"] = tempfile.mkdtemp(prefix="tetra-test-backups-")
for name in ("AI_PROVIDER", "AI_MODEL", "AI_BASE_URL", "AI_API_KEY", "OLLAMA_BASE_URL", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
    os.environ.pop(name, None)

import pytest

import backup
import db
import keystore
import path


@pytest.fixture(autouse=True)
def fresh_store(tmp_path, monkeypatch):
    """Every test gets an empty database, backup folder and keystore."""
    monkeypatch.setattr(db, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(backup, "BACKUP_DIR", tmp_path / "backups")
    monkeypatch.setattr(keystore, "SECRETS_DIR", tmp_path / "secrets")
    db.init()
    yield


@pytest.fixture
def open_path(monkeypatch):
    """Everything can be fought and sparred, for tests that are not about the path."""
    monkeypatch.setattr(path, "why_closed", lambda tier, target_id, cleared: "")
