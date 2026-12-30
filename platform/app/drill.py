"""Drills: a few minutes of small exercises on one topic, each marked at once.

A drill deals cards of four kinds:

    choice     pick an answer before the clock runs out; from the quick-check files
    order      put steps in order
    terminal   type the command that does a job; compared, never run
    explain    read a short passage, then answer about it in your own words

Choice and explain cards come from what every topic already has. Order and terminal
cards are written in `content/drills/<track>.yaml`. The server keeps no drill in
progress: it deals, it marks one card at a time, and the page decides what comes back.
Nothing here checks a topic off. Finishing pays a little XP, once a day for each topic.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import random
import re

import yaml

import commands
import company
import content
import db
import game
import quickcheck
import tutor
from ai.fallback import FallbackProvider
from ai.providers import AIDeclined, AIError, Provider

DRILL_DIR = content.CONTENT_DIR.parent / "drills"
MIN_STEPS, MAX_STEPS = 3, 7
MAX_TEXT = 2000
CHOICE_SECONDS = 20
CHOICES = 4
# A drill is quick. A model that takes longer than this to mark an answer is left out of it.
MODEL_SECONDS = 20
# Of the choices, how many come from earlier topics when there are any. Mixing old with new makes both last.
EARLIER = 2
_COMMON = frozenset(
    "the and for with this that these those what how why can you your from into are was not but have has its their they them "
    "will would about when where which while been being than then also only just more most some such over under after before "
    "does did done per one two all any our out who whose should could may might must each every other".split()
)
# How much of an answer's wording a passage must contain before its question is asked.
COVERED = 0.45
# The order cards are dealt in. A kind that has run out is passed over.
SEQUENCE = ("choice", "terminal", "order", "choice", "terminal", "explain", "choice", "terminal", "order", "choice")


class DrillError(Exception):
    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


def _flat(value) -> str:
    return " ".join(str(value or "").split())


def _build_order(raw: dict) -> dict:
    steps = [_flat(step) for step in raw.get("steps") or []]
    if not raw.get("q") or not raw.get("why") or not MIN_STEPS <= len(steps) <= MAX_STEPS or len(set(steps)) != len(steps):
        raise ValueError(f"an order card needs `q`, `why` and {MIN_STEPS} to {MAX_STEPS} different `steps`")
    return {"q": _flat(raw["q"]), "steps": steps, "why": _flat(raw["why"])}


def _build_terminal(raw: dict) -> dict:
    accept = [str(line).strip() for line in raw.get("accept") or []]
    if not all(raw.get(key) for key in ("q", "hint", "why")) or not accept:
        raise ValueError("a terminal card needs `q`, `accept`, `hint` and `why`")
    for line in accept:
        if not commands.parse(line):
            raise ValueError("an accepted command is empty")
    return {
        "q": _flat(raw["q"]),
        "accept": accept,
        "extra": [str(option) for option in raw.get("extra") or []],
        "output": str(raw.get("output") or "").strip("\n"),
        "hint": _flat(raw["hint"]),
        "why": _flat(raw["why"]),
    }


def _load() -> dict[str, dict[str, list[dict]]]:
    out = {}
    for file in sorted(DRILL_DIR.glob("*.yaml")):
        try:
            cards = content._read_yaml(file.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:
            raise content.ContentError(f"{file.name}: {exc}") from exc
        for name, raw in cards.items():
            topic_id = f"{file.stem}.{name}"
            try:
                if content.find_topic(topic_id) is None:
                    raise ValueError("unknown topic")
                unknown = company.strangers(json.dumps(raw), content.COMPANY)
                if unknown:
                    raise ValueError(f"{', '.join(unknown)} is not in company.yaml")
                out[topic_id] = {
                    "order": [_build_order(item) for item in raw.get("order") or []],
                    "terminal": [_build_terminal(item) for item in raw.get("terminal") or []],
                }
            except (ValueError, AttributeError, TypeError) as exc:
                raise content.ContentError(f"{file.name}: {topic_id}: {exc}") from exc
    return out


WRITTEN = _load()


def _topic(topic_id: str) -> dict:
    topic = content.find_topic(topic_id)
    if topic is None or topic["module_id"] == content.WORKSHOP:
        raise DrillError("There is no drill for this topic.", 404)
    return topic


def _earlier(topic_id: str) -> list[str]:
    """The topics of the same track that come before this one."""
    track = content.find_track(topic_id.split(".")[0])
    ids = [t["id"] for m in track["modules"] for t in m["topics"]]
    return ids[: ids.index(topic_id)]


def _shuffled(steps: list[str]) -> list[str]:
    """The same order every time, and never the right one."""
    mixed = sorted(steps, key=lambda text: hashlib.sha256(text.encode()).digest())
    return mixed if mixed != steps else [*mixed[1:], mixed[0]]


def _words(text: str) -> set[str]:
    # The first six letters are enough to match "encrypt" with "encryption". Words every sentence has say nothing.
    return {word[:6] for word in re.findall(r"[a-z0-9]{3,}", text.lower()) if word not in _COMMON}


def _passage(topic: dict, check: dict) -> str:
    """What to read before answering a check: the idea closest to it, then the section that covers most of it."""
    wanted = _words(check["a"]) | _words(check["q"])
    ideas = [idea["idea"] for idea in topic["ideas"]]
    sections = [topic["summary"], *("## " + part.strip() for part in re.split(r"^## ", topic["explanation"], flags=re.M)[1:])]

    def closest(texts: list[str]) -> str:
        found = [_words(text) for text in texts]

        def fit(at: int) -> tuple[float, float]:
            # A word few of the texts have says more about which one is meant. Among equals, the shorter one.
            shared = wanted & found[at]
            return sum(1 / sum(word in words for words in found) for word in shared), -len(texts[at])

        return texts[max(range(len(texts)), key=fit)] if texts else ""

    return "\n\n".join(filter(None, [closest(ideas), closest(sections)]))


def _readable(topic: dict) -> list[tuple[int, str]]:
    """The checks a passage prepares the learner for, as (index, passage). Some answers are not on the page in so many words."""
    found = []
    for n, check in enumerate(topic["checks"]):
        passage, answer = _passage(topic, check), _words(check["a"])
        found.append((len(answer & _words(passage)) / max(1, len(answer)), n, passage))
    best = max(share for share, _, _ in found)
    return [(n, passage) for share, n, passage in found if share >= min(COVERED, best)]


def deal(topic_id: str, rng: random.Random | None = None) -> dict:
    """A new drill. The cards carry no answers."""
    rng = rng or random.Random()
    topic = _topic(topic_id)
    written = WRITTEN.get(topic_id, {"order": [], "terminal": []})

    def choices(topic_ids: list[str]) -> list[dict]:
        found = [
            {"kind": "choice", "topic_id": tid, "n": n, "q": q["q"], "options": q["options"], "seconds": CHOICE_SECONDS}
            for tid in topic_ids
            for n, q in enumerate(quickcheck.view(tid)["questions"])
        ]
        return rng.sample(found, len(found))

    old = choices(_earlier(topic_id))[:EARLIER]
    check, passage = rng.choice(_readable(topic))
    piles = {
        "choice": choices([topic_id])[: CHOICES - len(old)] + old,
        "order": [
            {"kind": "order", "topic_id": topic_id, "n": n, "q": card["q"], "steps": _shuffled(card["steps"])}
            for n, card in enumerate(written["order"])
        ],
        "terminal": [
            {"kind": "terminal", "topic_id": topic_id, "n": n, "q": card["q"]} for n, card in enumerate(written["terminal"])
        ],
        "explain": [
            {
                "kind": "explain",
                "topic_id": topic_id,
                "n": check,
                "q": topic["checks"][check]["q"],
                "passage": passage,
            }
        ],
    }
    for kind in ("order", "terminal"):
        # Which cards come is random. The order they come in is the author's.
        room = SEQUENCE.count(kind)
        piles[kind] = sorted(rng.sample(piles[kind], min(room, len(piles[kind]))), key=lambda card: card["n"])
    cards = [piles[kind].pop(0) for kind in SEQUENCE if piles[kind]]
    return {"topic_id": topic_id, "title": topic["title"], "href": content.topic_href(topic), "cards": cards}


async def mark(topic_id: str, kind: str, n: int, text: str, steps: list[str], provider: Provider | None) -> dict:
    """Mark one card.

    `result` is right, partly or wrong. For an explain card with no model it is None, and the
    learner compares. An empty `text` is giving up.
    """
    topic = _topic(topic_id)
    piles = {
        "choice": quickcheck.QUIZZES.get(topic_id, []),
        "explain": topic["checks"],
        **WRITTEN.get(topic_id, {}),
    }
    if not 0 <= n < len(piles.get(kind, [])):
        raise DrillError("No such card.", 404)
    if len(text) > MAX_TEXT:
        raise DrillError(f"Keep it under {MAX_TEXT} characters.")
    card, text = piles[kind][n], text.strip()
    if kind == "choice":
        marked = quickcheck.mark(topic_id, n, text)
        reply = {"result": "right" if marked["right"] else "wrong", "say": marked["why"], "answer": marked["answer"]}
    elif kind == "order":
        reply = {"result": "right" if steps == card["steps"] else "wrong", "say": card["why"], "steps": card["steps"]}
    elif kind == "terminal":
        reply = _run(card, text)
    else:
        reply = await _explained(topic, card, text, provider)
    db.mark_active()
    return reply


def _run(card: dict, line: str) -> dict:
    """A wrong command gets a nudge and leaves the answer unsaid, so it can be tried again."""
    done = {"say": card["why"], "answer": card["accept"][0], "output": card["output"]}
    if not line:
        return {"result": "wrong", **done}
    try:
        off = commands.compare(line, card["accept"], card["extra"])
    except commands.CommandError as exc:
        off = str(exc)
    return {"result": "wrong", "say": off, "hint": card["hint"], "retry": True} if off else {"result": "right", **done}


async def _explained(topic: dict, check: dict, text: str, provider: Provider | None) -> dict:
    if not text:
        return {"result": "wrong", "say": "", "answer": check["a"]}
    if provider is not None:
        try:
            # With a second model, each gets half of the time.
            share = MODEL_SECONDS / 2 if isinstance(provider, FallbackProvider) else MODEL_SECONDS
            marked = await asyncio.wait_for(tutor.mark_words(provider, topic, check, text, share), MODEL_SECONDS)
            return {**marked, "answer": check["a"]}
        except asyncio.TimeoutError:
            return {"result": None, "say": "Your AI model is not answering right now. Compare your answer yourself.", "answer": check["a"]}
        except AIDeclined as exc:
            raise DrillError(str(exc), 422) from exc
        except AIError as exc:
            return {"result": None, "say": f"{exc} Compare your answer yourself.", "answer": check["a"]}
    return {"result": None, "say": "", "answer": check["a"]}


def finish(topic_id: str) -> dict:
    """XP for showing up, the first time each day for each topic."""
    _topic(topic_id)
    earned = game.DRILL_XP if db.pay_drill(topic_id, game.DRILL_XP) else 0
    return {"xp_awarded": earned, "streak": game.streak(db.active_days(), db.now().date())}
