"""The learner's standing: XP, level, what is cleared, and what to do next."""

from __future__ import annotations

import content
import db
import game
import names
import path
import retention

_GAME_KEY = "game"
_SETUP_KEY = "setup"


def difficulty() -> str:
    saved = (db.get_setting(_GAME_KEY) or {}).get("difficulty")
    return saved if saved in game.DIFFICULTIES else game.DEFAULT_DIFFICULTY


def interview_mode() -> bool:
    return (db.get_setting(_GAME_KEY) or {}).get("interview") is True


def save_game(new_difficulty: str, interview: bool) -> None:
    if new_difficulty not in game.DIFFICULTIES:
        raise ValueError("Unknown difficulty")
    db.set_setting(_GAME_KEY, {"difficulty": new_difficulty, "interview": interview})


def finish_setup() -> None:
    db.set_setting(_SETUP_KEY, {"done": True})


def setup_done() -> bool:
    """Someone who already has progress is never sent through first-run setup."""
    return db.get_setting(_SETUP_KEY) is not None or bool(db.visited()) or db.total_xp() > 0


def _next_step(cleared: dict, patrol: list[dict]) -> dict:
    """One suggestion, in priority order: today's patrol, a test that is ready, the next unbeaten topic."""
    if patrol:
        return {"kind": "review", "title": "Daily review", "href": "/"}

    live = [t for t in content.TRACKS if t["status"] == "live"]
    standing = path.standing(cleared)
    # Stay in a track the learner has started; otherwise begin with the first one.
    started = [t for t in live if any(key.split(":", 1)[1].startswith(t["id"] + ".") for key in cleared)]
    unfinished = [t for t in started if f"track:{t['id']}" not in cleared]
    for track in unfinished or [t for t in live if f"track:{t['id']}" not in cleared]:
        for module in track["modules"]:
            for topic in module["topics"]:
                if standing[track["id"]]["topics"][topic["id"]] != path.DONE:
                    return {"kind": "topic", "title": topic["title"], "href": content.topic_href(topic), "id": topic["id"], "module": module["title"], "track": track["title"]}
            if f"module:{module['id']}" not in cleared:
                return {"kind": "module_boss", "title": module["title"], "href": f"/track/{track['id']}", "track": track["title"]}
        return {"kind": "track_boss", "title": track["title"], "href": f"/track/{track['id']}", "track": track["title"]}
    if path.capstone(cleared)["state"] == path.OPEN:
        return {"kind": "capstone", "title": content.THE_CAPSTONE["title"], "href": "/"}
    return {"kind": "done", "title": "Every live track is cleared", "href": "/"}


def summary() -> dict:
    cleared = db.cleared()
    patrol = [topic["title"] for topic in retention.patrol()]
    return {
        **game.player_summary(db.total_xp()),
        "names": names.get(),
        "setup_done": setup_done(),
        "streak": game.streak(db.active_days(), db.now().date()),
        "difficulty": difficulty(),
        "interview": interview_mode(),
        "cleared": cleared,
        "path": path.standing(cleared),
        "capstone": path.capstone(cleared),
        "retention": retention.by_track(),
        "visited": db.visited(),
        "patrol": patrol,
        "reviews_due": len(retention.due()),
        "next": _next_step(cleared, patrol),
        "recent": db.recent_fights(5),
    }
