import json

import pytest

import boss
import content
import db
import game
import path
import player
from ai.providers import MockProvider

TRACKS = [t["id"] for t in content.TRACKS if t["id"] != path.FIRST_TRACK]


def clear_tracks(*ids):
    for track_id in ids:
        fight = db.create_fight("track", track_id, "easy", {})
        db.finish_fight(fight, {}, "won", 80, 2, 0)


def begin(ai=True):
    return boss.start("capstone", "capstone", "normal", ai_ready=ai)


async def live_through(fight_id, defend):
    """Every hands-on step solved, and every question in words given the share `defend` of its points."""
    view = boss.view(db.get_fight(fight_id))
    while view["phase"] != "done":
        question = content.THE_CAPSTONE["questions"][view["idx"]]
        size = len(question["rubric"])
        reply = json.dumps({"points": [{"point": i, "shown": "full"} for i in range(round(size * defend))], "wrong_claims": [], "feedback": "ok", "followup": ""})
        marks = [p["lines"][0] for p in question["problems"]] if question["move"] == "spot" else None
        view = await boss.answer(fight_id, question.get("solution", "an answer"), MockProvider([reply]), marks)
    return view


def test_it_goes_through_all_four_tracks():
    assert {q["topic_id"].split(".")[0] for q in content.THE_CAPSTONE["questions"]} == set(TRACKS) == {"cloud", "appsec", "devsecops", "ai"}
    assert len(content.THE_CAPSTONE["questions"]) == game.TIERS["capstone"]["questions"]


def test_it_opens_only_when_every_track_boss_is_down():
    clear_tracks(*TRACKS[:-1])
    with pytest.raises(boss.FightError, match="every track") as caught:
        begin()
    assert caught.value.status == 409
    assert path.capstone(db.cleared()) == {"state": "later", "left": [content.find_track(TRACKS[-1])["title"]], "tracks": 4}
    clear_tracks(TRACKS[-1])
    assert path.capstone(db.cleared())["state"] == "open"
    assert begin()


def test_the_map_suggests_it_once_everything_else_is_done():
    clear_tracks(*[t["id"] for t in content.TRACKS])
    assert player.summary()["next"]["kind"] == "capstone"


async def test_every_step_is_asked_in_order_even_after_a_perfect_start():
    clear_tracks(*TRACKS)
    view = await live_through(begin(), 1)
    asked = [q["exchange"][0]["text"] for q in view["history"]]
    assert asked == [q["q"] for q in content.THE_CAPSTONE["questions"]]
    assert (view["status"], view["hp"], view["result"]["average"]) == ("won", 0, 100)
    assert view["result"]["xp_awarded"] == 3000
    assert view["back"] == "/" and view["next"] is None
    assert path.capstone(db.cleared())["state"] == "done" and player.summary()["capstone"]["state"] == "done"


async def test_hands_on_skill_alone_does_not_win_it():
    clear_tracks(*TRACKS)
    view = await live_through(begin(), 0)
    assert view["status"] == "lost"
    assert {gap["topic"]["title"] for gap in view["result"]["gaps"]} == {content.find_topic(q["topic_id"])["title"] for q in content.THE_CAPSTONE["questions"] if q["move"] == "defend"}


async def test_there_is_a_clock_only_when_the_learner_wants_one():
    clear_tracks(*TRACKS)
    assert boss.view(db.get_fight(begin()))["seconds_left"] is None
