from datetime import date, datetime, timedelta, timezone

import game


def test_boss_hp_is_pass_score_per_question():
    assert game.boss_hp("topic", "normal") == 3 * 65
    assert game.boss_hp("module", "hard") == 5 * 80


def test_stars_need_a_win():
    assert game.stars(95, won=False) == 0
    assert game.stars(95, won=True) == 3
    assert game.stars(80, won=True) == 2
    assert game.stars(66, won=True) == 1


def test_fight_xp_scales_with_score_and_difficulty():
    assert game.fight_xp("topic", "easy", 100, True, False) == 50
    assert game.fight_xp("topic", "hard", 100, True, False) == 100
    assert game.fight_xp("module", "normal", 80, True, False) == 240


def test_self_graded_and_lost_fights_pay_less():
    assert game.fight_xp("topic", "normal", 100, True, True) == 38
    assert game.fight_xp("topic", "normal", 40, False, False) == 8


def test_replay_pays_only_the_improvement():
    assert game.xp_to_award(60, 0) == 60
    assert game.xp_to_award(75, 60) == 15
    assert game.xp_to_award(40, 60) == 0


def test_levels_follow_the_square_root_curve():
    assert [game.level_for(xp) for xp in (0, 99, 100, 399, 400, 900)] == [1, 1, 2, 2, 3, 4]
    assert game.xp_for_level(3) == 400


def test_player_summary_reports_progress_within_the_level():
    summary = game.player_summary(250)
    assert summary["level"] == 2
    assert (summary["level_floor"], summary["level_ceiling"]) == (100, 400)
    assert summary["level_pct"] == 50
    assert game.player_summary(400)["level"] == 3


def test_rank_counts_held_topics():
    assert game.rank(0) == {"rank": None, "next_rank": {"name": "Recruit", "needs": 1}}
    assert game.rank(7) == {"rank": "Analyst", "next_rank": {"name": "Engineer", "needs": 1}}
    assert game.rank(24) == {"rank": "Sentinel", "next_rank": None}


def test_review_schedule_stretches_then_resets_on_failure():
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert game.next_review(-1, True, now) == (0, now + timedelta(days=3))
    assert game.next_review(0, True, now) == (1, now + timedelta(days=7))
    assert game.next_review(3, True, now) == (3, now + timedelta(days=60))
    assert game.next_review(2, False, now) == (0, now + timedelta(days=1))


def test_streak_counts_weeks_with_three_active_days():
    thursday = date(2026, 1, 15)
    back = lambda *days: {thursday - timedelta(days=n) for n in days}
    assert game.streak(back(0, 2), thursday) == {"weeks": 0, "days_this_week": 2, "days_needed": 3}
    assert game.streak(back(0, 1, 2), thursday)["weeks"] == 1
    last_week = back(5, 7, 9)
    assert game.streak(last_week, thursday)["weeks"] == 1, "an unfinished week does not break the streak"
    assert game.streak(last_week | back(0, 1, 3) | back(12, 14, 16), thursday)["weeks"] == 3
    assert game.streak(back(12, 14, 16), thursday)["weeks"] == 0


def test_defend_score_comes_from_the_points_shown():
    assert game.defend_score(4, 4) == 100 and game.defend_score(3, 2) == 67
    assert game.defend_score(4, 2, partial=1) == 62
    assert game.defend_score(4, 3, wrong_claims=1) == 65
    assert game.defend_score(4, 3, wrong_claims=9) == 55 and game.defend_score(4, 0, wrong_claims=2) == 0
