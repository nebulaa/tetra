from datetime import timedelta

import db
import retention

FIRST, SECOND = "cloud.iam.policy-evaluation", "cloud.iam.roles-and-sts"


def won(tier, target_id):
    db.finish_fight(db.create_fight(tier, target_id, "easy", {"questions": []}), {"questions": []}, "won", 90, 3, 50)


def later(monkeypatch, days):
    moment = db.now() + timedelta(days=days)
    monkeypatch.setattr(db, "now", lambda: moment)


def test_a_topic_is_held_only_when_passed_three_weeks_after_it_was_checked_off(monkeypatch):
    won("topic", FIRST)
    retention.begin(FIRST)
    later(monkeypatch, 10)
    assert retention.reviewed(FIRST, True) is False and db.held() == set()
    later(monkeypatch, 21)
    assert retention.reviewed(FIRST, False) is False
    assert retention.reviewed(FIRST, True) is True and db.held() == {FIRST}
    assert retention.reviewed(FIRST, True) is False, "a topic becomes held once"
    assert retention.by_track()["cloud"]["rank"] == "Recruit"


def test_topics_checked_off_by_a_module_boss_can_be_held(monkeypatch):
    won("module", "cloud.iam")
    later(monkeypatch, 30)
    assert retention.reviewed(SECOND, True) is True


def test_forgetting_makes_a_topic_rusty_and_takes_nothing_away(monkeypatch):
    won("topic", FIRST)
    retention.begin(FIRST)
    db.set_held(FIRST)
    later(monkeypatch, 90)
    assert retention.reviewed(FIRST, False) is False
    later(monkeypatch, 2)
    cloud = retention.by_track()["cloud"]
    assert (cloud["held"], cloud["rusty"], cloud["rank"]) == ([FIRST], [FIRST], "Recruit")


def test_foundations_and_workshop_lessons_give_no_rank():
    db.set_held("foundations.basics.shared-language")
    db.set_held("workshop.terraform-state")
    ranks = retention.by_track()
    assert ranks["foundations"]["rank"] is None and len(ranks["foundations"]["held"]) == 1
    assert ranks["cloud"]["rank"] is None and "workshop" not in ranks


def test_held_topics_are_part_of_progress():
    db.set_held(FIRST)
    saved = db.dump_progress()
    db.replace_progress({})
    assert db.held() == set()
    db.replace_progress(saved)
    assert db.held() == {FIRST}
