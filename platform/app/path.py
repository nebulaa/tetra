"""The path through each track: what is checked off, what is open, and what comes later.

Every track is open from the start, and any topic can be read or practised.
A topic is checked off when its test was passed, or its module's was. Its test opens
once every topic it needs is checked off, so a track branches. Someone who knows
more can take the test of a module whose needs they meet, or of this module or the
next one.

A passed quick check also opens a topic. It checks nothing off, but it is
recorded in the track's standing as `known`, so the learner can see it.
Everything else is worked out from won fights. Reviews and Workshop lessons are not on the path.
"""

from __future__ import annotations

import content
import db

FIRST_TRACK = "foundations"

DONE, OPEN, LATER = "done", "open", "later"


def checked_off(cleared: dict) -> set[str]:
    """Topic ids. `cleared` is `db.cleared()`."""
    done = set()
    for track in content.TRACKS:
        for module in track["modules"]:
            by_boss = f"module:{module['id']}" in cleared
            done.update(t["id"] for t in module["topics"] if by_boss or f"topic:{t['id']}" in cleared)
    return done


def _outside(module: dict) -> set[str]:
    """What a module needs from other modules."""
    own = {t["id"] for t in module["topics"]}
    return {need for t in module["topics"] for need in t["needs"]} - own


def _track(track: dict, cleared: dict, done: set[str], known: set[str]) -> dict:
    """The track's state, with the state of each of its topics and module tests."""
    modules = track["modules"]
    everything = [t for m in modules for t in m["topics"]]
    topics = {
        t["id"]: DONE if t["id"] in done else OPEN if t["id"] in known or done.issuperset(t["needs"]) else LATER
        for t in everything
    }
    # The one to suggest: authored order puts every topic after what it needs.
    current = next((t for t in everything if t["id"] not in done), None)
    at = len(modules)
    if current:
        at = next(i for i, m in enumerate(modules) if m["id"] == current["module_id"])
    bosses = {
        m["id"]: DONE if f"module:{m['id']}" in cleared
        else OPEN if i <= at + 1 or done.issuperset(_outside(m)) else LATER
        for i, m in enumerate(modules)
    }
    final = DONE if f"track:{track['id']}" in cleared else OPEN if set(bosses.values()) == {DONE} else LATER
    passed = [t["id"] for t in everything if t["id"] in known]
    return {"current": current["id"] if current else None, "final": final, "topics": topics, "bosses": bosses, "known": passed}


def standing(cleared: dict) -> dict[str, dict]:
    """Every live track's state, by track id."""
    done, known = checked_off(cleared), db.known()
    return {t["id"]: _track(t, cleared, done, known) for t in content.TRACKS if t["status"] == "live"}


def capstone(cleared: dict) -> dict:
    """The Capstone opens once every Track's final test is passed. Foundations's is a warm-up and does not count."""
    needed = [t for t in content.TRACKS if t["status"] == "live" and t["id"] != FIRST_TRACK]
    left = [t["title"] for t in needed if f"track:{t['id']}" not in cleared]
    done = f"{content.CAPSTONE}:{content.CAPSTONE}" in cleared
    return {"state": DONE if done else LATER if left else OPEN, "left": left, "tracks": len(needed)}


def why_closed(tier: str, target_id: str, cleared: dict) -> str:
    """What to do first, as a sentence for the learner. '' when it can be tested now."""
    if tier == "review" or target_id.split(".")[0] == content.WORKSHOP:
        return ""
    if tier == content.CAPSTONE:
        return "Pass the final test of every track first." if capstone(cleared)["state"] == LATER else ""
    track_id = target_id.split(".")[0]
    state = standing(cleared).get(track_id)
    if state is None:
        return ""  # not something that exists, which the caller reports better
    kind = {"topic": state["topics"], "module": state["bosses"], "track": {track_id: state["final"]}}[tier]
    if kind.get(target_id, OPEN) != LATER:
        return ""
    if tier == "track":
        return "Pass every module test in this track first."
    if tier == "topic":
        done = checked_off(cleared)
        missing = [n for n in content.find_topic(target_id)["needs"] if n not in done]
    else:
        missing = [state["current"]]
    return f"Check off {' and '.join(content.find_topic(n)['title'] for n in missing)} first."
