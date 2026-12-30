"""Game rules: difficulty, XP, levels, stars, reviews. Pure functions, no I/O."""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta

DIFFICULTIES = {
    "easy": {"seconds": 180, "pass_score": 50, "xp_multiplier": 1.0},
    "normal": {"seconds": 120, "pass_score": 65, "xp_multiplier": 1.5},
    "hard": {"seconds": 75, "pass_score": 80, "xp_multiplier": 2.0},
}
DEFAULT_DIFFICULTY = "normal"

# followups: interview probes per question, by difficulty.
TIERS = {
    "topic": {"questions": 3, "base_xp": 50, "followups": {"easy": 0, "normal": 1, "hard": 1}},
    "module": {"questions": 5, "base_xp": 200, "followups": {"easy": 1, "normal": 2, "hard": 2}},
    "track": {"questions": 3, "base_xp": 1000, "followups": {"easy": 2, "normal": 3, "hard": 3}},
    # The Capstone asks every step of the attack, in order.
    "capstone": {"questions": 7, "base_xp": 2000, "followups": {"easy": 1, "normal": 2, "hard": 2}},
    # A patrol asks one question for each topic that is due. Base XP is for each of them.
    "review": {"questions": 1, "base_xp": 15, "followups": {"easy": 0, "normal": 0, "hard": 1}},
}

# Failed questions a test survives. Only a module test is long enough for a limit to matter.
SHIELDS = {"module": 3}
SELF_GRADE_XP_FACTOR = 0.5
# Interview Mode puts a clock on every answer and pays more. Final tests always use it.
INTERVIEW_XP_FACTOR = 1.25
ALWAYS_INTERVIEW = ("track",)
DEFEAT_XP_FACTOR = 0.25
# An answer may arrive this long after the timer ends before it counts as timed out.
GRACE_SECONDS = 10
# Below this score the examiner probes again, if it has follow-ups left. Hard always probes.
PROBE_BELOW = 85

PARTIAL_POINT = 0.5
# Each confident false claim costs this much, up to the limit, however good the rest is.
WRONG_CLAIM_COST = 10
MAX_WRONG_CLAIMS = 2
# For each line marked in a Spot question that is fine as written.
WRONG_MARK_COST = 20

# Editing a policy takes longer than saying what is wrong with it.
REPAIR_TIME_FACTOR = 2

# For finishing a Drill, once a day for each topic. Small, because a Drill proves nothing.
DRILL_XP = 10

# Held topics a track's Rank takes. A finished track has 24.
RANKS = ((1, "Recruit"), (3, "Analyst"), (8, "Engineer"), (16, "Architect"), (24, "Sentinel"))

REVIEW_INTERVALS_DAYS = (3, 7, 21, 60)
REVIEW_RETRY_DAYS = 1
# Active days that make a week count. A daily streak would punish the gaps that reviews depend on.
STREAK_DAYS = 3


def boss_hp(tier: str, difficulty: str) -> int:
    """HP the learner must burn down. Each answer deals its score as damage."""
    return TIERS[tier]["questions"] * DIFFICULTIES[difficulty]["pass_score"]


def passed(score: int, difficulty: str) -> bool:
    return score >= DIFFICULTIES[difficulty]["pass_score"]


def defend_score(rubric_size: int, full: int, partial: int = 0, wrong_claims: int = 0) -> int:
    """Score for an answer in the learner's own words. A half-covered point counts half; false claims cost points."""
    earned = 100 * (full + PARTIAL_POINT * partial) / rubric_size
    return max(0, round(earned) - WRONG_CLAIM_COST * min(wrong_claims, MAX_WRONG_CLAIMS))


def spot_score(problems: int, found: int, wrong_marks: int) -> int:
    """Score for marking the faulty lines of an Exhibit."""
    return max(0, round(100 * found / problems) - WRONG_MARK_COST * wrong_marks)


def repair_score(works: float, stops: float) -> int:
    """Shares, 0 to 1, of what must work and what must be stopped. Multiplied, so locking everyone out earns nothing."""
    return round(100 * works * stops)


def stars(average: float, won: bool) -> int:
    if not won:
        return 0
    if average >= 90:
        return 3
    if average >= 75:
        return 2
    return 1


def fight_xp(tier: str, difficulty: str, average: float, won: bool, self_graded: float, interview: bool = False) -> int:
    """`self_graded` is the share of the answers, 0 to 1, that the learner graded themselves."""
    xp = TIERS[tier]["base_xp"] * (average / 100) * DIFFICULTIES[difficulty]["xp_multiplier"]
    xp *= 1 - self_graded * (1 - SELF_GRADE_XP_FACTOR)
    if interview and tier not in ALWAYS_INTERVIEW:  # a final test's base XP already counts the clock
        xp *= INTERVIEW_XP_FACTOR
    if not won:
        xp *= DEFEAT_XP_FACTOR
    return round(xp)


def xp_to_award(fight_value: int, best_so_far: int) -> int:
    """A replay pays only the improvement over the best earlier fight on the same target."""
    return max(0, fight_value - best_so_far)


def level_for(xp: int) -> int:
    return math.isqrt(max(0, xp) // 100) + 1


def xp_for_level(level: int) -> int:
    return (level - 1) ** 2 * 100


def rank(held: int) -> dict:
    """The Rank this many Held topics earn, None before the first, and the next one."""
    reached = [name for needed, name in RANKS if held >= needed]
    ahead = next(({"name": name, "needs": needed - held} for needed, name in RANKS if held < needed), None)
    return {"rank": reached[-1] if reached else None, "next_rank": ahead}


def player_summary(xp: int) -> dict:
    level = level_for(xp)
    floor, ceiling = xp_for_level(level), xp_for_level(level + 1)
    return {
        "xp": xp,
        "level": level,
        "level_floor": floor,
        "level_ceiling": ceiling,
        "level_pct": round((xp - floor) / (ceiling - floor) * 100),
    }


def next_review(stage: int, review_passed: bool, now: datetime) -> tuple[int, datetime]:
    """Stage and due time after a review. Stage -1 means the topic was just cleared."""
    if not review_passed:
        return 0, now + timedelta(days=REVIEW_RETRY_DAYS)
    stage = min(stage + 1, len(REVIEW_INTERVALS_DAYS) - 1)
    return stage, now + timedelta(days=REVIEW_INTERVALS_DAYS[stage])


def streak(active_days: set[date], today: date) -> dict:
    """Weeks in a row, Monday to Sunday, with enough active days. This week counts once it has them and breaks nothing until it ends."""

    def active(monday: date) -> int:
        return sum(monday + timedelta(days=n) in active_days for n in range(7))

    this_week = today - timedelta(days=today.weekday())
    weeks = int(active(this_week) >= STREAK_DAYS)
    week = this_week - timedelta(days=7)
    while active(week) >= STREAK_DAYS:
        weeks += 1
        week -= timedelta(days=7)
    return {"weeks": weeks, "days_this_week": active(this_week), "days_needed": STREAK_DAYS}
