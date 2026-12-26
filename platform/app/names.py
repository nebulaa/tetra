"""What the learner calls themselves and their tutor.

Names are shown in the app and placed in the model's prompts, so they are short
plain text: enough for a name, too little for instructions.
"""

from __future__ import annotations

import re

import db

DEFAULT_TUTOR = "Oracle"
MAX_LENGTH = 24

_NAME = re.compile(r"\w[\w '’.\-]*")


def _clean(name: str) -> str:
    """The name with tidy spacing, or '' for none. Raises ValueError when it is not a plain name."""
    name = " ".join(str(name).split())
    if not name:
        return ""
    if len(name) > MAX_LENGTH:
        raise ValueError(f"Names can be up to {MAX_LENGTH} characters.")
    if not _NAME.fullmatch(name):
        raise ValueError("Names can use letters, numbers, spaces, hyphens, dots and apostrophes.")
    return name


def get() -> dict:
    """`character` is '' until the learner picks one. `tutor` always has a value."""
    saved = db.get_profile()
    result = {}
    for key in ("character", "tutor"):
        try:
            result[key] = _clean(saved.get(key) or "")
        except ValueError:
            result[key] = ""  # an edited archive can hold anything
    result["tutor"] = result["tutor"] or DEFAULT_TUTOR
    return result


def save(character: str, tutor: str) -> None:
    db.set_profile(_clean(character), _clean(tutor))
