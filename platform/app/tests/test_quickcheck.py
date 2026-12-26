from fastapi.testclient import TestClient

import content
import db
import main
import path
import quickcheck

client = TestClient(main.app)
FIRST = "foundations.basics.linux-git-http"
LAST = "foundations.basics.shared-language"


def right(topic_id):
    return [q["right"] for q in quickcheck.QUIZZES[topic_id]]


def test_every_curriculum_topic_has_one():
    topics = {t["id"] for track in content.TRACKS for m in track["modules"] for t in m["topics"]}
    assert set(quickcheck.QUIZZES) == topics


def test_the_right_answer_is_not_sent_as_such_or_always_first():
    body = client.get(f"/api/quiz/{FIRST}").json()
    assert set(body["questions"][0]) == {"q", "options"} and body["taken"] is False
    first = [quickcheck._shuffled(q["options"])[0] == q["right"] for qs in quickcheck.QUIZZES.values() for q in qs]
    assert 0.2 < sum(first) / len(first) < 0.5


def test_each_answer_is_marked_with_its_reason():
    question = quickcheck.QUIZZES[LAST][0]
    wrong = client.post(f"/api/quiz/{LAST}/0", json={"answer": ""}).json()
    assert wrong == {"right": False, "answer": question["right"], "why": question["why"]}
    assert client.post(f"/api/quiz/{LAST}/0", json={"answer": question["right"]}).json()["right"] is True
    assert client.post(f"/api/quiz/{LAST}/3", json={"answer": ""}).status_code == 404
    assert db.quick_check(LAST) is None


def test_passing_opens_the_topic_and_checks_nothing_off():
    assert path.standing({})["foundations"]["topics"][LAST] == "later"
    result = client.post(f"/api/quiz/{LAST}", json={"answers": right(LAST)}).json()
    assert result == {"correct": 3, "total": 3, "passed": True, "can_test": True}
    assert path.standing(db.cleared())["foundations"]["topics"][LAST] == "open"
    assert path.checked_off(db.cleared()) == set() and db.total_xp() == 0


def test_one_wrong_answer_does_not_open_it():
    result = client.post(f"/api/quiz/{LAST}", json={"answers": [*right(LAST)[:2], ""]}).json()
    assert (result["passed"], result["can_test"]) == (False, False)
    assert client.get(f"/api/quiz/{LAST}").json()["taken"] is True


def test_it_opens_a_later_topic_in_any_track():
    topic = "cloud.iam.policy-evaluation"
    assert client.post(f"/api/quiz/{topic}", json={"answers": right(topic)}).json()["can_test"] is True


def test_workshop_lessons_have_none():
    assert client.get("/api/quiz/workshop.nope").json()["questions"] == []
    assert client.post("/api/quiz/workshop.nope", json={"answers": []}).status_code == 404
