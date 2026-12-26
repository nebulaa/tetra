import re

import pytest

import content


def test_live_tracks_have_modules_and_a_final_boss():
    live = [t for t in content.TRACKS if t["status"] == "live"]
    assert {"foundations", "cloud", "ai"} <= {t["id"] for t in live}
    for track in live:
        assert track["modules"]
        assert len(track["questions"]) >= content.MIN_TRACK_SCENARIOS


def test_every_topic_can_be_read_checked_and_fought():
    for topic in content.all_topics():
        assert topic["summary"]
        assert topic["resources"], topic["id"]
        assert len(topic["checks"]) >= content.MIN_CHECKS, topic["id"]
        assert len(topic["questions"]) >= content.MIN_BOSS_QUESTIONS, topic["id"]


def test_ids_are_unique_and_lookups_agree():
    ids = [t["id"] for t in content.all_topics()]
    assert len(ids) == len(set(ids))
    topic = content.find_topic("cloud.iam.policy-evaluation")
    assert topic["module_id"] == "cloud.iam"
    assert content.find_module("cloud.iam")["track_id"] == "cloud"


def test_module_scenarios_point_at_real_topics():
    for topic_or_none in (q["topic_id"] for t in content.TRACKS for m in t["modules"] for q in m["questions"]):
        assert topic_or_none is None or content.find_topic(topic_or_none)


def test_the_map_and_topic_page_never_expose_rubrics():
    assert "rubric" not in repr(content.tree())
    page = content.topic_page(content.find_topic("ai.prompt-injection.defenses"))
    assert "rubric" not in repr(page)
    assert page["prev"] == "indirect-injection" and page["next"] is None


def test_a_coming_soon_track_carries_an_outline_only(tmp_path):
    (tmp_path / "t").mkdir()
    (tmp_path / "t" / "track.yaml").write_text("title: T\ndescription: d\nstatus: coming_soon\noutline: [One]\n")
    [soon] = content.load(tmp_path)
    assert soon["outline"] == ["One"] and not soon["modules"]


def test_a_topic_without_enough_questions_is_rejected(tmp_path):
    module = tmp_path / "t" / "01-m"
    module.mkdir(parents=True)
    (tmp_path / "t" / "track.yaml").write_text("title: T\ndescription: d\n")
    (module / "module.yaml").write_text("title: M\nsummary: s\n")
    (module / "01-a.md").write_text(
        "---\ntitle: A\nsummary: s\nchecks:\n  - {q: a, a: b}\n  - {q: c, a: d}\nboss:\n  questions:\n    - {q: one, rubric: [x, y]}\n---\nbody\n"
    )
    with pytest.raises(content.ContentError, match="at least 3 questions"):
        content.load(tmp_path)


def _topic(tmp_path, extra):
    module = tmp_path / "t" / "01-m"
    module.mkdir(parents=True)
    path = module / "01-a.md"
    questions = "".join("    - {q: q, rubric: [x, y]}\n" for _ in range(3))
    path.write_text(
        f"---\ntitle: A\nsummary: s\n{extra}checks:\n  - {{q: a, a: b}}\n  - {{q: c, a: d}}\nboss:\n  questions:\n{questions}---\nbody\n"
    )
    return lambda: content._load_topic(path, "t.m")


def _idea_yaml(ids, opener="opener: What happens?\n"):
    return opener + "ideas:\n" + "".join(f"  - {{id: {i}, title: t, idea: the point}}\n" for i in ids)


def test_a_topic_may_have_ordered_ideas_or_none(tmp_path):
    topic = _topic(tmp_path, _idea_yaml(["d", "c", "b", "a"]))()
    assert [i["id"] for i in topic["ideas"]] == ["d", "c", "b", "a"] and topic["opener"] == "What happens?"
    assert _topic(tmp_path / "bare", "")()["ideas"] == []


@pytest.mark.parametrize(
    "extra, message",
    [
        (_idea_yaml(["a", "b", "c"]), "4 to 7 ideas"),
        (_idea_yaml(["a", "b", "c", "a"]), "different from each other"),
        (_idea_yaml(["a", "b", "c", "Not_A_Slug"]), "lowercase words"),
        (_idea_yaml(["a", "b", "c", "d"], opener=""), "needs an `opener`"),
        ("opener: Why?\n", "needs `ideas`"),
    ],
)
def test_malformed_ideas_stop_the_app_with_a_reason(tmp_path, extra, message):
    with pytest.raises(content.ContentError, match=message):
        _topic(tmp_path, extra)()


def test_cloud_identity_has_ideas_and_the_page_does_not_give_them_away():
    for topic in content.find_module("cloud.iam")["topics"]:
        assert len(topic["ideas"]) >= content.MIN_IDEAS
        page = content.topic_page(topic)
        assert [set(i) for i in page["ideas"]] == [{"id", "title"}] * len(topic["ideas"])
        assert not any(idea["idea"] in repr(page["ideas"]) for idea in topic["ideas"])


def test_a_question_can_only_test_ideas_its_topic_has(tmp_path):
    with pytest.raises(content.ContentError, match="names an idea"):
        content._questions([{"q": "q", "rubric": ["x", "y"], "ideas": ["nope"]}], tmp_path, "p", None, [{"id": "a"}])


def test_the_start_of_the_path_can_be_sparred_and_its_questions_cover_every_idea():
    modules = ["foundations.basics", "foundations.systems", "foundations.practice", "cloud.foundations", "cloud.iam"]
    for topic in (t for m in modules for t in content.find_module(m)["topics"]):
        assert {i for q in topic["questions"] for i in q["ideas"]} == {i["id"] for i in topic["ideas"]} != set(), topic["id"]
    assert all(len(t["questions"]) >= 6 for t in content.find_module("cloud.iam")["topics"])


def test_exhibits_use_only_the_listed_names():
    known = content.COMPANY
    fine = "111122223333 444455556666 app.acme.example evil.example repo:acme/bookings acme/*"
    assert content.company.strangers(fine, known) == []
    odd = "999988887777 admin.acme.example acme/secret"
    assert content.company.strangers(odd, known) == ["999988887777", "admin.acme.example", "acme/secret"]
    with pytest.raises(content.ContentError, match="company.yaml"):
        content._questions([{"q": "x", "rubric": ["a", "b"], "exhibit": {"title": "x", "language": "text", "text": "Account 999988887777."}}], "module.yaml", "m")


# Words from other businesses. The example company makes booking software for clinics (company.yaml).
ELSEWHERE = re.compile(r"\b(hotels?|guests?|flights?|passengers?|travellers?|restaurants?)\b", re.IGNORECASE)


def test_exhibits_stay_in_the_clinic_business():
    found = []
    for track in content.TRACKS:
        for module in track["modules"]:
            asked = [*module["questions"], *(q for t in module["topics"] for q in t["questions"])]
            told = {q["id"]: q["exhibit"] for q in asked if q.get("exhibit")}
            found += [f"{where}: {match[0]}" for where, part in told.items() for match in ELSEWHERE.finditer(str(part))]
    assert found == []
