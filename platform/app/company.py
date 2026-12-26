"""The placeholder names that Exhibits share, and the check that content uses no others."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

_ACCOUNT = re.compile(r"(?<!\d)\d{12}(?!\d)")
_HOST = re.compile(r"\b[a-z0-9.-]+\.example\b")
_REPOSITORY = re.compile(r"\bacme/[a-z0-9_-]+")


def load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def strangers(text: str, company: dict) -> list[str]:
    """Account ids, hosts and repositories in the text that the company file does not list."""
    accounts = {a["id"] for a in [*company["accounts"], *company["outsiders"]]}
    # Other parties may have any .example host. Only the company's own are listed.
    hosts = {*company["hosts"], "acme.example"}
    repositories = {r["name"] for r in company["repositories"]}
    found = [a for a in _ACCOUNT.findall(text) if a not in accounts]
    found += [h for h in _HOST.findall(text) if h.endswith("acme.example") and h not in hosts]
    found += [r for r in _REPOSITORY.findall(text) if r not in repositories]
    return found
