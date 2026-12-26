import json
import random
from datetime import timedelta

import pytest

import boss
import content
import db
import game
import spar
from ai.providers import AIDeclined, AIError, MockProvider

TOPIC = "cloud.iam.policy-evaluation"

pytestmark = pytest.mark.usefixtures("open_path")


@pytest.fixture(autouse=True)
def ten_point_rubrics(monkeypatch):
    """Only Defend questions, with ten points each, so `reply` can earn any score that is a multiple of five."""
    owners = [*content.TRACKS, *(m for t in content.TRACKS for m in t["modules"]), *content.all_topics()]
    for owner in owners:
        monkeypatch.setitem(owner, "questions", [{**q, "rubric": [f"Rubric point {c}" for c in "ABCDEFGHIJ"]} for q in owner["questions"] if q["move"] == "defend"])


def reply(score, followup="", wrong=()):
    full, half = divmod(score, 10)
    shown = ["full"] * full + ["partial"] * bool(half)
    points = [{"point": i, "shown": s} for i, s in enumerate(shown)]
    return json.dumps({"points": points, "wrong_claims": list(wrong), "feedback": "ok", "followup": followup})


def start(tier="topic", target=TOPIC, difficulty="easy", ai=True, interview=False):
    return boss.start(tier, target, difficulty, ai_ready=ai, interview=interview, rng=random.Random(1))


async def fight_out(fight_id, score):
    """Answer until the fight ends."""
    view = boss.view(db.get_fight(fight_id))
    while view["phase"] != "done":
        view = await boss.answer(fight_id, "an answer", MockProvider([reply(score)]))
    return view


class Failing(MockProvider):
    async def chat(self, system, messages, schema=None):
        raise AIError("The provider is down.")


async def test_a_fight_ends_the_moment_the_boss_has_no_health_left():
    view = await fight_out(start(), 100)
    assert view["status"] == "won" and view["hp"] == 0
    assert (view["total"], view["idx"], len(view["history"])) == (3, 2, 2)
    result = view["result"]
    assert (result["average"], result["stars"], result["verdict"]) == (100, 3, "understood")
    assert result["xp_awarded"] == 50 == db.total_xp()
    assert db.cleared() == {f"topic:{TOPIC}": {"stars": 3, "score": 100}}
    assert db.get_review(TOPIC)["stage"] == 0


async def test_the_boss_sees_the_question_rubric_and_grounding_material():
    fight_id = start()
    provider = MockProvider([reply(100)])
    await boss.answer(fight_id, "my answer", provider)

    call = provider.calls[0]
    payload = json.loads(call["messages"][0]["content"])
    assert payload["exchange"][-1] == {"role": "learner", "text": "my answer"}
    assert len(payload["rubric"]) >= 2 and payload["difficulty"] == "easy"
    assert "IAM policy evaluation" in call["system"]


async def test_a_weak_answer_gets_a_follow_up_and_the_rescore_replaces_the_first_score():
    fight_id = start(difficulty="normal")
    provider = MockProvider([reply(40, followup="And across accounts?"), reply(90)])

    view = await boss.answer(fight_id, "first try", provider)
    assert view["phase"] == "answer" and view["idx"] == 0
    assert view["current"]["is_followup"]
    assert view["current"]["exchange"][-1] == {"role": "boss", "text": "And across accounts?"}
    assert view["current"]["rubric"] is None

    view = await boss.answer(fight_id, "second try", provider)
    assert view["idx"] == 1
    assert view["history"][0]["score"] == 90
    assert provider.calls[1]["messages"][0]["content"].count("learner") == 2


async def test_easy_topic_fights_never_follow_up():
    fight_id = start(difficulty="easy")
    view = await boss.answer(fight_id, "x", MockProvider([reply(40, followup="Tell me more")]))
    assert view["idx"] == 1


async def test_a_gremlin_has_no_shields_to_lose_and_asks_every_question():
    view = await fight_out(start(), 10)
    assert (view["shields_max"], len(view["history"]), view["status"]) == (0, 3, "lost")


async def test_failing_three_questions_loses_to_a_module_boss():
    fight_id = start("module", "cloud.iam", "easy")
    provider = MockProvider([reply(10)] * 3)
    for _ in range(3):
        view = await boss.answer(fight_id, "weak", provider)

    assert view["status"] == "lost" and view["shields"] == 0
    assert view["result"]["verdict"] == "not_yet" and view["result"]["stars"] == 0
    assert view["result"]["gaps"], "what to go back to is listed"
    assert db.cleared() == {}


async def test_a_replay_pays_only_the_improvement():
    await fight_out(start(), 60)
    assert db.total_xp() == 30
    view = await fight_out(start(), 100)
    assert view["result"]["xp_awarded"] == 20
    assert db.total_xp() == 50


async def test_without_a_model_the_learner_grades_against_the_revealed_rubric_for_half_xp():
    fight_id = start(ai=False)
    for _ in range(2):
        view = await boss.answer(fight_id, "my answer", None)
        assert view["phase"] == "selfgrade"
        rubric = view["current"]["rubric"]
        view = await boss.self_grade(fight_id, list(range(len(rubric))))

    assert view["status"] == "won" and view["mode"] == "self"
    assert view["result"]["xp_awarded"] == 25


async def test_a_model_failure_mid_fight_falls_back_to_self_grading():
    fight_id = start()
    view = await boss.answer(fight_id, "my answer", Failing())
    assert view["phase"] == "selfgrade" and view["mode"] == "self"
    assert "provider is down" in view["notice"]
    view = await boss.self_grade(fight_id, [0])
    assert view["idx"] == 1 and view["phase"] == "answer"


async def test_losing_the_model_between_answers_also_means_half_xp():
    fight_id = start()
    view = await boss.answer(fight_id, "my answer", None)
    assert view["phase"] == "selfgrade" and view["mode"] == "self" and view["notice"]
    assert db.get_fight(fight_id)["state"]["self_graded"] is True


class Declining(MockProvider):
    async def chat(self, system, messages, schema=None):
        raise AIDeclined()


async def test_a_declined_answer_can_be_reworded_and_costs_nothing():
    fight_id = start()
    with pytest.raises(boss.FightError, match="another way"):
        await boss.answer(fight_id, "how the attack works", Declining())
    view = boss.view(db.get_fight(fight_id))
    assert view["mode"] == "ai" and view["phase"] == "answer" and view["idx"] == 0
    assert len(view["current"]["exchange"]) == 1
    view = await boss.answer(fight_id, "reworded", MockProvider([reply(100)]))
    assert view["idx"] == 1


async def test_an_answer_after_the_timer_scores_zero_without_asking_the_model():
    fight_id = start(interview=True)
    fight = db.get_fight(fight_id)
    fight["state"]["asked_at"] = (db.now() - timedelta(seconds=180 + game.GRACE_SECONDS + 1)).isoformat()
    db.save_fight_state(fight_id, fight["state"])

    provider = MockProvider()
    view = await boss.answer(fight_id, "too late", provider)
    assert provider.calls == []
    assert view["history"][0]["score"] == 0


async def test_without_interview_mode_there_is_no_clock():
    fight_id = start()
    fight = db.get_fight(fight_id)
    fight["state"]["asked_at"] = (db.now() - timedelta(days=2)).isoformat()
    db.save_fight_state(fight_id, fight["state"])
    assert boss.view(fight)["seconds_left"] is None and boss.view(fight)["interview"] is False
    view = await boss.answer(fight_id, "slow and steady", MockProvider([reply(80)]))
    assert view["history"][0]["score"] == 80


async def test_interview_mode_pays_more():
    view = await fight_out(start(interview=True), 100)
    assert view["result"]["xp_awarded"] == 62


async def test_the_final_boss_always_uses_the_clock_and_old_fights_keep_theirs():
    await fight_out(start("module", "foundations.basics"), 100)
    fight = db.get_fight(start("track", "foundations"))
    assert boss.view(fight)["interview"] is True and boss.view(fight)["seconds_left"] > 0
    del fight["state"]["interview"]
    assert boss.view(fight)["interview"] is True


async def test_answering_out_of_turn_is_rejected():
    fight_id = start(ai=False)
    await boss.answer(fight_id, "x", None)
    with pytest.raises(boss.FightError):
        await boss.answer(fight_id, "again", None)


async def test_module_bosses_get_a_written_debrief():
    fight_id = start("module", "foundations.basics", "easy")
    provider = MockProvider([reply(100)] * 3 + [json.dumps({"summary": "Solid on boundaries."})])
    for _ in range(3):
        view = await boss.answer(fight_id, "good", provider)
    assert view["result"]["summary"] == "Solid on boundaries."


async def test_a_module_fight_mixes_scenarios_with_questions_from_its_topics():
    fight = db.get_fight(start("module", "cloud.iam"))
    ids = [q["id"] for q in fight["state"]["questions"]]
    assert len(ids) == 5 == len(set(ids))
    assert any(i.startswith("cloud.iam#") for i in ids)
    assert any(i.startswith("cloud.iam.") for i in ids)


OTHER, THIRD = "foundations.basics.shared-language", "cloud.iam.roles-and-sts"


def tomorrow(monkeypatch, days=1):
    moment = db.now() + timedelta(days=days)
    monkeypatch.setattr(db, "now", lambda: moment)


async def test_a_patrol_settles_each_due_topic_by_itself(monkeypatch):
    for topic in (TOPIC, OTHER):
        db.set_review(topic, 0, db.now() - timedelta(minutes=5))
    db.set_review(THIRD, 0, db.now() + timedelta(days=2))
    fight_id = start("review", "patrol")
    asked = [q["topic_id"] for q in db.get_fight(fight_id)["state"]["questions"]]
    assert set(asked) == {TOPIC, OTHER}

    view = await boss.answer(fight_id, "ok", MockProvider([reply(100)]))
    assert view["phase"] == "answer" and db.get_review(asked[0])["stage"] == 1, "settled before the patrol is over"
    view = await boss.answer(fight_id, "no", MockProvider([reply(10)]))
    assert view["status"] == "lost", "a high score on one topic does not cover for another"
    assert view["result"]["xp_awarded"] == 15 and db.get_review(asked[1])["stage"] == 0
    assert db.cleared() == {}, "a review is not a clear"

    tomorrow(monkeypatch, 1.5)
    assert [q["topic_id"] for q in db.get_fight(start("review", "patrol"))["state"]["questions"]] == [asked[1]]


async def test_there_is_one_patrol_a_day_of_at_most_five(monkeypatch):
    for topic in content.all_topics()[:7]:
        db.set_review(topic["id"], 0, db.now())
    view = await fight_out(start("review", "patrol"), 100)
    assert view["total"] == 5 and view["status"] == "won"
    with pytest.raises(boss.FightError, match="Nothing is due"):
        start("review", "patrol")
    tomorrow(monkeypatch)
    assert len(db.get_fight(start("review", "patrol"))["state"]["questions"]) == 2


async def test_a_second_patrol_begun_the_same_day_pays_nothing_twice():
    db.set_review(TOPIC, 0, db.now())
    first, second = start("review", "patrol"), start("review", "patrol")
    await fight_out(first, 100)
    assert (await fight_out(second, 100))["result"]["xp_awarded"] == 0
    assert db.get_review(TOPIC)["stage"] == 1


def test_unknown_targets_and_difficulties_are_rejected(monkeypatch):
    with pytest.raises(boss.FightError):
        start(target="cloud.iam.nope")
    with pytest.raises(boss.FightError):
        start(difficulty="nightmare")
    planned = {**content.find_track("cloud"), "status": "coming_soon"}
    monkeypatch.setitem(content._TRACKS, "cloud", planned)
    with pytest.raises(boss.FightError):
        start("track", "cloud")


def spar_reply(verdict, shown):
    idea = content.find_topic(TOPIC)["ideas"][0]["id"]
    words = {"right": "", "wrong": "", "fact": "A fact.", "question": "Next?", "beyond_page": False}
    return json.dumps({**words, "kind": "answer", "verdict": verdict, "ideas": [{"id": idea, "shown": shown}]})


async def test_checking_off_a_topic_shows_how_far_the_learner_came():
    provider = MockProvider([spar_reply("wrong", "shaky"), spar_reply("right", "understood")])
    await spar.reply(TOPIC, "it is allowed", 1, provider)
    await spar.reply(TOPIC, "denied by default", 3, provider)
    fight_id = start()
    await boss.answer(fight_id, "a fine answer", MockProvider([reply(70)]))
    view = await boss.answer(fight_id, "my best answer", MockProvider([reply(95)]))

    growth = view["result"]["growth"]
    assert growth["first"] == {"question": content.find_topic(TOPIC)["opener"], "answer": "it is allowed"}
    assert (growth["best"]["answer"], growth["best"]["score"]) == ("my best answer", 95)
    title = content.find_topic(TOPIC)["ideas"][0]["title"]
    assert growth["turned_around"] == [{"title": title, "first": "it is allowed", "best": "denied by default"}]

    again = await fight_out(start(), 100)
    assert again["result"]["growth"] is None, "a topic is checked off once"


async def test_without_a_spar_the_first_fight_is_where_they_started():
    lost = start()
    await boss.answer(lost, "", MockProvider())
    await boss.answer(lost, "a weak answer", MockProvider([reply(10)]))
    await boss.answer(lost, "another", MockProvider([reply(10)]))
    growth = (await fight_out(start(), 100))["result"]["growth"]
    assert growth["first"]["answer"] == "a weak answer" and growth["turned_around"] == []


async def test_a_first_try_win_has_nothing_to_compare_and_points_onward():
    view = await fight_out(start(target="foundations.basics.linux-git-http"), 100)
    assert view["result"]["growth"]["first"] is None and view["result"]["growth"]["best"]
    assert view["next"]["href"].startswith("/track/foundations/basics/")
    lost = await fight_out(start(), 0)
    assert lost["next"] is None and lost["result"]["growth"] is None


def ids(fight_id):
    return [q["id"] for q in db.get_fight(fight_id)["state"]["questions"]]


async def test_a_rematch_asks_what_the_learner_has_not_met_yet(monkeypatch):
    topic = content.find_topic(TOPIC)
    pool = [{**topic["questions"][0], "id": f"{TOPIC}#{n}"} for n in range(1, 7)]
    monkeypatch.setitem(topic, "questions", pool)
    first, second = start(), None
    await fight_out(first, 10)
    second = start()
    assert not set(ids(first)) & set(ids(second))
    await fight_out(second, 10)
    assert db.times_asked() == {q["id"]: 1 for q in pool}


async def test_a_question_never_reached_still_counts_as_new():
    fight_id = start()
    await fight_out(fight_id, 100)
    assert set(db.times_asked()) == set(ids(fight_id)[:2])


async def test_a_loss_shows_what_was_hit_and_names_the_idea_but_not_the_answers(monkeypatch):
    topic = content.find_topic(TOPIC)
    ideas = topic["ideas"]
    monkeypatch.setitem(topic, "questions", [{**q, "ideas": [ideas[1]["id"]]} for q in topic["questions"]])
    lost = start()
    view = await fight_out(lost, 20)
    rubric = db.get_fight(lost)["state"]["questions"][0]["rubric"]
    closed = view["history"][0]
    assert (closed["rubric"], closed["hit"], closed["missed"]) == (rubric[:2], [0, 1], 8)
    gap = view["result"]["gaps"][0]
    assert (gap["missed"], gap["ideas"], gap["spar"]) == ([], [ideas[1]["title"]], True)
    assert not any(point in json.dumps(view) for point in rubric[2:])

    provider = MockProvider([spar_reply("right", "shaky")])
    await spar.reply(TOPIC, "a guess", 1, provider)
    sent = json.loads(provider.calls[0]["messages"][0]["content"])["ideas"]
    assert [i["lost_on_in_a_fight"] for i in sent][:3] == [False, True, False]


async def test_the_full_rubric_appears_after_a_win_and_after_grading_yourself():
    view = await fight_out(start(), 90)
    assert len(view["history"][0]["rubric"]) == view["history"][0]["missed"] + 9 and view["result"]["gaps"][0]["missed"]

    own = start(ai=False)
    while (view := boss.view(db.get_fight(own)))["phase"] != "done":
        await boss.answer(own, "x", None)
        await boss.self_grade(own, [])
    assert view["status"] == "lost" and view["history"][0]["rubric"]


async def test_wrong_claims_cost_points_and_are_shown_even_after_a_loss():
    view = await fight_out(start(), 15)
    assert (view["history"][0]["halfway"], view["history"][0]["partial"]) == (1, [])
    fight_id = start()
    view = await boss.answer(fight_id, "x", MockProvider([reply(90, wrong=["You said SCPs grant access. They do not."])]))
    assert view["history"][0]["score"] == 80
    assert view["history"][0]["wrong_claims"] == ["You said SCPs grant access. They do not."]


async def test_a_reply_that_names_no_points_falls_back_to_self_grading():
    view = await boss.answer(start(), "x", MockProvider(['{"score": 100, "feedback": "Great"}']))
    assert view["phase"] == "selfgrade"


async def test_a_review_weeks_later_holds_the_topic_and_names_the_rank(monkeypatch):
    await fight_out(start(), 100)
    tomorrow(monkeypatch, 22)
    view = await fight_out(start("review", "patrol"), 90)
    assert view["result"]["held"] == [{"title": "IAM policy evaluation", "track": "Cloud Security", "rank": "Recruit"}]
