import json
import random

import pytest

import boss
import content
import db
import iam_policy
import moves
from ai.providers import MockProvider

TOPIC = "cloud.iam.policy-evaluation"
TEXT = "{\n  one: 1\n  two: 2\n  three: 3\n  four: 4\n}"


def question(**changes):
    raw = {
        "move": "spot",
        "exhibit": {"title": "A file", "text": TEXT},
        "problems": [{"find": "two: 2", "why": "Two is bad."}, {"find": "three: 3\n  four: 4", "why": "So are these."}],
    }
    return {**raw, **changes}


def test_problems_are_found_by_their_text():
    built = moves.build(question())
    assert [p["lines"] for p in built["problems"]] == [[3], [4, 5]]
    assert built["rubric"] == ["Two is bad.", "So are these."]


@pytest.mark.parametrize(
    ("marks", "score", "hit", "wrong"),
    [
        ([3, 4], 100, [0, 1], []),
        ([3, 4, 5], 100, [0, 1], []),
        ([5], 50, [1], []),
        ([2, 3, 4], 80, [0, 1], [2]),
        ([1, 3, 4, 6, 99, -1], 100, [0, 1], []),  # brackets and lines that do not exist are ignored
        ([2], 0, [], [2]),
    ],
)
def test_spot_scores_by_the_lines_marked(marks, score, hit, wrong):
    result = moves.grade_spot(moves.build(question()), marks)
    assert (result["score"], result["hit"], result["wrong_marks"]) == (score, hit, wrong)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"move": "guess"}, "move must be"),
        ({"exhibit": None}, "needs an `exhibit`"),
        ({"problems": []}, "needs `problems`"),
        ({"problems": [{"find": "five", "why": "x"}]}, "exactly once"),
        ({"problems": [{"find": "two", "why": "x"}, {"find": "2", "why": "y"}]}, "different lines"),
        ({"exhibit": {"title": "x", "text": "a\n" * 50}}, "at most"),
    ],
)
def test_a_badly_written_question_is_refused(changes, message):
    with pytest.raises(moves.MoveError, match=message):
        moves.build(question(**changes))


def test_marking_every_line_never_passes():
    for topic in content.all_topics():
        for q in topic["questions"]:
            if q["move"] == "spot":
                everything = range(1, len(q["exhibit"]["text"].split("\n")) + 1)
                assert moves.grade_spot(q, list(everything))["score"] == 0, q["id"]


@pytest.mark.usefixtures("open_path")
class TestInAFight:
    def start(self, ai=False):
        return boss.start("topic", TOPIC, "normal", ai_ready=ai, rng=random.Random(1))

    def answers(self, fight_id):
        return [p["lines"][0] for p in db.get_fight(fight_id)["state"]["questions"][0]["problems"]]

    def test_a_gremlin_opens_with_one_spot_and_then_talks(self):
        asked = db.get_fight(self.start())["state"]["questions"]
        assert [q["move"] for q in asked] == ["spot", "defend", "defend"]

    async def test_spot_needs_no_model_and_pays_in_full(self):
        fight_id = self.start()
        view = await boss.answer(fight_id, "", None, self.answers(fight_id))
        assert (view["phase"], view["idx"], view["history"][0]["score"]) == ("answer", 1, 100)
        while view["phase"] != "done":
            await boss.answer(fight_id, "x", None)
            view = await boss.self_grade(fight_id, [0, 1, 2, 3, 4])
        # Two answers, one of them self-graded: three quarters of the usual 75.
        assert view["status"] == "won" and view["result"]["xp_value"] == 56

    async def test_what_was_missed_stays_hidden_until_a_win(self):
        fight_id = self.start(ai=True)
        first, second = self.answers(fight_id)
        view = await boss.answer(fight_id, "", MockProvider(), [first, 2])
        closed = view["history"][0]
        assert (closed["score"], closed["missed"], closed["spotted"]["missed"], closed["spotted"]["wrong"]) == (30, 1, [], [2])
        assert first in closed["spotted"]["found"] and "fine as written" in closed["feedback"]
        while view["phase"] != "done":
            view = await boss.answer(fight_id, "", MockProvider())
        why = db.get_fight(fight_id)["state"]["questions"][0]["problems"][1]["why"]
        assert view["status"] == "lost" and why not in json.dumps(view)

    async def test_giving_up_scores_zero(self):
        view = await boss.answer(self.start(), "words do not answer this", None)
        assert view["idx"] == 1 and view["history"][0]["score"] == 0


ESCALATION = "cloud.iam.privilege-escalation"


def repairs(topic=ESCALATION):
    return next(q for q in content.find_topic(topic)["questions"] if q["move"] == "repair")


def test_repair_accepts_any_policy_that_behaves():
    q = repairs()
    assert moves.grade_repair(q, q["solution"])["score"] == 100
    by_deny = json.loads(q["exhibit"]["text"])
    elsewhere = {"Effect": "Deny", "Action": "iam:PassRole", "NotResource": "arn:aws:iam::111122223333:role/app/bookings-*"}
    other_service = {"Effect": "Deny", "Action": "iam:PassRole", "Resource": "*", "Condition": {"StringNotEquals": {"iam:PassedToService": "lambda.amazonaws.com"}}}
    by_deny["Statement"] += [elsewhere, other_service]
    assert moves.grade_repair(q, json.dumps(by_deny))["score"] == 100


def test_repair_pays_nothing_for_no_change_or_for_locking_everyone_out():
    q = repairs()
    assert moves.grade_repair(q, q["exhibit"]["text"])["score"] == 0
    locked = json.loads(q["exhibit"]["text"])
    locked["Statement"] = [{"Effect": "Deny", "Action": "*", "Resource": "*"}]
    result = moves.grade_repair(q, json.dumps(locked))
    assert result["score"] == 0 and "No longer works" in result["feedback"]


def test_a_half_fix_earns_part_and_says_what_is_left():
    q = repairs()
    result = moves.grade_repair(q, q["solution"].replace("role/app/bookings-*", "role/app/*"))
    assert result["score"] == 67 and "billing-export" in result["feedback"]


def test_a_condition_the_exercise_knows_nothing_about_is_not_judged():
    q = repairs()
    with pytest.raises(iam_policy.PolicyError, match="aws:sourceip"):
        moves.grade_repair(q, q["solution"].replace("iam:PassedToService", "aws:SourceIp"))


def test_a_repair_question_must_be_broken_and_have_a_working_solution():
    q = repairs()
    raw = {"move": "repair", "policy": "identity", "exhibit": q["exhibit"], "solution": q["solution"]}
    raw["requests"] = [
        {"what": "a", "must": "allow", "action": "lambda:CreateFunction", "resource": "arn:aws:lambda:eu-west-1:111122223333:function:bookings-a"},
        {"what": "b", "must": "deny", "action": "iam:PassRole", "resource": "arn:aws:iam::111122223333:role/x", "context": {"iam:PassedToService": "lambda.amazonaws.com"}},
    ]
    assert moves.build(raw)["rubric"] == ["Works: a", "Refused: b"]
    with pytest.raises(moves.MoveError, match="solution does not pass"):
        moves.build({**raw, "solution": q["exhibit"]["text"]})
    with pytest.raises(moves.MoveError, match="already passes"):
        moves.build({**raw, "exhibit": {"title": "x", "text": q["solution"]}})


@pytest.mark.usefixtures("open_path")
class TestRepairInAFight:
    def start(self, interview=False):
        return boss.start("topic", ESCALATION, "normal", ai_ready=False, interview=interview, rng=random.Random(1))

    async def test_a_typing_slip_costs_nothing(self):
        fight_id = self.start()
        with pytest.raises(boss.FightError, match="not valid JSON"):
            await boss.answer(fight_id, '{"Version": ', None)
        view = boss.view(db.get_fight(fight_id))
        assert view["idx"] == 0 and len(view["current"]["exchange"]) == 1
        assert len(view["current"]["repair"]["must_work"]) == 3 and view["current"]["repair"]["must_stop"] == 3

    async def test_one_more_try_after_hearing_what_is_left(self):
        fight_id = self.start()
        q = repairs()
        half = q["solution"].replace("role/app/bookings-*", "role/app/*")
        view = await boss.answer(fight_id, half, None)
        assert view["idx"] == 0 and view["current"]["is_followup"] and view["current"]["repair"]["text"] == half
        assert "Still possible" in view["current"]["exchange"][-1]["text"]
        view = await boss.answer(fight_id, q["solution"], None)
        assert view["idx"] == 1 and view["history"][0]["score"] == 100 and view["history"][0]["solution"] is None

    async def test_giving_up_on_the_second_try_keeps_the_first_score(self):
        fight_id = self.start()
        await boss.answer(fight_id, repairs()["solution"].replace("role/app/bookings-*", "role/app/*"), None)
        view = await boss.answer(fight_id, "", None)
        assert view["idx"] == 1 and view["history"][0]["score"] == 67

    def test_a_repair_gets_twice_the_time(self):
        assert boss.view(db.get_fight(self.start(interview=True)))["seconds"] == 240
