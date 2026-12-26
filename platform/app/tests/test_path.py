import pytest

import boss
import content
import db
import path
import player
import spar
from ai.providers import MockProvider

FOUNDATIONS = [t["id"] for t in content.find_module("foundations.basics")["topics"]]
FOUNDATION_MODULES = [m["id"] for m in content.find_track("foundations")["modules"]]
CLOUD = content.find_track("cloud")["modules"]
CLOUD_START = [t["id"] for t in CLOUD[0]["topics"]]


def won(tier, *targets):
    for target in targets:
        fight = db.create_fight(tier, target, "easy", {})
        db.finish_fight(fight, {}, "won", 80, 2, 0)


def fight(tier, target):
    return boss.start(tier, target, "easy", ai_ready=True)


def refused(tier, target):
    with pytest.raises(boss.FightError) as caught:
        fight(tier, target)
    assert caught.value.status == 409
    return str(caught.value)


def test_a_new_learner_can_fight_the_first_gremlin_and_nothing_later():
    assert fight("topic", FOUNDATIONS[0])
    assert refused("topic", FOUNDATIONS[1]) == f"Check off {content.find_topic(FOUNDATIONS[0])['title']} first."
    assert fight("topic", CLOUD_START[0]), "every track is open from the start"


def test_checking_off_a_topic_opens_the_next_one_only():
    won("topic", FOUNDATIONS[0])
    state = path.standing(db.cleared())["foundations"]
    assert [state["topics"][t] for t in FOUNDATIONS] == ["done", "open", "later"]
    assert state["current"] == FOUNDATIONS[1]
    assert fight("topic", FOUNDATIONS[0]), "a rematch is always allowed"


def test_several_tracks_can_run_at_once():
    assert fight("topic", CLOUD_START[0])
    won("topic", CLOUD_START[0])
    assert fight("topic", content.find_track("ai")["modules"][0]["topics"][0]["id"])


def test_a_track_branches_into_several_open_topics():
    won("topic", *FOUNDATIONS)
    won("topic", CLOUD_START[0])
    state = path.standing(db.cleared())["cloud"]
    assert [state["topics"][t] for t in CLOUD_START] == ["done", "open", "open"]
    assert state["current"] == CLOUD_START[1]
    assert fight("topic", CLOUD_START[2]), "a branch can be taken before the suggested one"
    message = refused("topic", "cloud.compute.ec2-imds")
    assert all(content.find_topic(t)["title"] in message for t in content.find_topic("cloud.compute.ec2-imds")["needs"])


def test_a_topic_needs_only_earlier_topics_of_its_track():
    for track in content.TRACKS:
        seen = set()
        for topic in (t for m in track["modules"] for t in m["topics"]):
            assert seen.issuperset(topic["needs"])
            seen.add(topic["id"])


def test_a_module_boss_can_be_challenged_early_and_checks_off_its_topics():
    won("module", "foundations.basics")
    assert path.checked_off(db.cleared()) == set(FOUNDATIONS)
    assert fight("module", CLOUD[0]["id"]) and fight("module", CLOUD[1]["id"])
    assert CLOUD_START[0] in path.standing(db.cleared())["cloud"]["topics"]
    assert "first" in refused("module", CLOUD[2]["id"])

    won("module", CLOUD[1]["id"])  # skipping ahead leaves the earlier module to do
    state = path.standing(db.cleared())["cloud"]
    assert state["current"] == CLOUD_START[0]
    assert {state["topics"][t["id"]] for t in CLOUD[1]["topics"]} == {"done"}


async def test_topics_checked_off_by_a_module_boss_come_back_for_review():
    fight_id = fight("module", "foundations.basics")
    view = boss.view(db.get_fight(fight_id))
    while view["phase"] != "done":
        view = await boss.answer(fight_id, "word " * 80, MockProvider())
    assert all(db.get_review(t)["stage"] == 0 for t in FOUNDATIONS)


def test_the_final_boss_waits_for_every_module_boss():
    won("topic", *FOUNDATIONS)
    assert "every module test" in refused("track", "foundations")
    won("module", *FOUNDATION_MODULES)
    assert fight("track", "foundations")


def test_progress_from_before_the_path_is_kept():
    later = CLOUD[2]["topics"][0]["id"]
    won("topic", later)
    state = path.standing(db.cleared())["cloud"]
    assert state["topics"][later] == "done" and state["current"] == CLOUD_START[0]
    assert fight("topic", later)


def test_reviews_and_workshop_lessons_are_never_blocked():
    db.set_review(CLOUD[3]["topics"][0]["id"], 0, db.now())
    assert fight("review", "patrol")
    assert path.why_closed("topic", "workshop.passkeys-1", {}) == ""


async def test_a_later_topic_can_be_practised_but_not_tested():
    topic = "cloud.iam.policy-evaluation"
    assert (await spar.reply(topic, "a guess", 1, MockProvider()))["turns"]
    assert "first" in refused("topic", topic)


def test_the_suggestion_follows_the_path():
    won("module", *FOUNDATION_MODULES)
    assert player.summary()["next"]["kind"] == "track_boss"
    won("track", "foundations")
    appsec = content.find_track("appsec")["modules"][0]["topics"][0]["id"]
    assert player.summary()["next"]["href"] == content.topic_href(content.find_topic(appsec))


def test_unknown_targets_are_not_called_locked():
    with pytest.raises(boss.FightError) as caught:
        fight("topic", "cloud.iam.nope")
    assert caught.value.status == 404


def test_tracks_run_in_the_suggested_order():
    assert [t["id"] for t in content.TRACKS] == ["foundations", "appsec", "cloud", "devsecops", "ai"]


def test_a_passed_quick_check_is_recorded_in_the_track_but_checks_nothing_off():
    db.save_quick_check(FOUNDATIONS[1], True)
    db.save_quick_check(FOUNDATIONS[2], False)
    state = path.standing(db.cleared())["foundations"]
    assert state["known"] == [FOUNDATIONS[1]]
    assert state["topics"][FOUNDATIONS[1]] == "open"
