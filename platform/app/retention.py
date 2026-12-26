"""What the learner still knows weeks later: the review schedule, Held topics, and Rank.

A topic is Held once a review of it is passed at least HELD_AFTER after it was
checked off. It stays Held, so a Rank never drops. A topic whose review is overdue
is rusty, which is only a sign on the Map.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import content
import db
import game

HELD_AFTER = timedelta(days=21)
PATROL_SIZE = 5
PATROL = "patrol"


def due() -> list[dict]:
    """Topics whose review has come, the longest overdue first."""
    return [topic for topic_id in db.due_reviews() if (topic := content.find_topic(topic_id))]


def patrol() -> list[dict]:
    """Today's reviews, from every track together. Empty once a patrol is finished, so a backlog is spread over days."""
    last = db.last_finished("review")
    if last and datetime.fromisoformat(last).date() == db.now().date():
        return []
    return due()[:PATROL_SIZE]


def begin(topic_id: str) -> None:
    """Start the schedule for a topic that was just checked off."""
    if db.get_review(topic_id) is None:
        stage, due = game.next_review(-1, True, db.now())
        db.set_review(topic_id, stage, due)


def reviewed(topic_id: str, passed: bool) -> bool:
    """Move the topic's schedule after a review. True when that makes it Held."""
    review = db.get_review(topic_id)
    stage, due = game.next_review(review["stage"] if review else -1, passed, db.now())
    db.set_review(topic_id, stage, due)
    if not passed or topic_id in db.held():
        return False
    first = db.first_win(topic_id)
    if first is None or db.now() - datetime.fromisoformat(first) < HELD_AFTER:
        return False
    db.set_held(topic_id)
    return True


def by_track() -> dict[str, dict]:
    """For each live track: its Held topics, its rusty ones, the Rank, and how many more Held topics the next Rank takes."""
    held, due = db.held(), set(db.due_reviews())
    out = {}
    for track in content.TRACKS:
        topics = [t["id"] for m in track["modules"] for t in m["topics"]]
        count = sum(t in held for t in topics)
        out[track["id"]] = {
            "held": [t for t in topics if t in held],
            "rusty": [t for t in topics if t in due],
            # Foundations is too short to be a specialism.
            **(game.rank(count) if track["id"] != "foundations" else {"rank": None, "next_rank": None}),
        }
    return out
