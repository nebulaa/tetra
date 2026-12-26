"""Tests: question, answer (against a clock in Interview Mode), score, optional interview follow-up, result.

A fight is a row in `fights` whose `state` JSON holds everything needed to
resume it, so a restart or a page reload does not lose a fight in progress.

A Defend question is answered in words. With a model, the examiner scores it and may
probe with follow-ups. With no model, or if the model fails mid-fight, the
learner grades themselves against the revealed rubric for reduced XP. The other
moves are scored by rules, with or without a model.
"""

from __future__ import annotations

import random
from datetime import datetime

import content
import db
import game
import iam_policy
import moves
import path
import retention
import spar
import tutor
from ai.providers import AIDeclined, AIError, Provider

NO_ANSWER = "(no answer)"
_SILENCE = (NO_ANSWER, "(no answer in time)")  # the second is how older fights recorded it


class FightError(Exception):
    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


def _target(tier: str, target_id: str) -> tuple[dict, str]:
    """The thing being fought over and where the learner returns to afterwards."""
    if tier == "review" and target_id == retention.PATROL:
        return {"title": "Daily review", "topics": retention.patrol()}, "/"
    if tier in ("topic", "review"):  # reviews were one topic each before patrols
        topic = content.find_topic(target_id)
        if topic is None:
            raise FightError("Topic not found", 404)
        return topic, content.topic_href(topic)
    if tier == "module":
        module = content.find_module(target_id)
        if module is None:
            raise FightError("Module not found", 404)
        return module, f"/track/{module['track_id']}"
    if tier == "track":
        track = content.find_track(target_id)
        if track is None or track["status"] != "live":
            raise FightError("Track not found", 404)
        return track, f"/track/{track['id']}"
    if tier == content.CAPSTONE and target_id == content.CAPSTONE:
        return content.THE_CAPSTONE, "/"
    raise FightError("Unknown test tier")


def _pick_questions(tier: str, target: dict, rng: random.Random) -> list[dict]:
    """Questions the learner has met least often come first, in random order among equals."""
    count = game.TIERS[tier]["questions"]
    asked = db.times_asked()

    def freshest(questions: list[dict]) -> list[dict]:
        return sorted(rng.sample(questions, len(questions)), key=lambda q: asked.get(q["id"], 0))

    if tier == "topic":
        # At most one hands-on question of each kind, then the rest in the learner's own words.
        by_move = {move: freshest([q for q in target["questions"] if q["move"] == move]) for move in moves.ORDER}
        hands_on = [by_move[move][0] for move in moves.ORDER if move != moves.DEFEND and by_move[move]]
        return hands_on + by_move[moves.DEFEND][: count - len(hands_on)]
    if tier == "review":
        return rng.sample([freshest(t["questions"])[0] for t in target["topics"]], len(target["topics"]))
    if tier == content.CAPSTONE:
        return target["questions"]  # they tell one story, so always all of them and in order
    if tier == "track":
        return freshest(target["questions"])[:count]
    # Module test: cross-topic scenarios first, then one question from each topic in turn.
    picked = freshest(target["questions"])[:3]
    pools = [freshest(t["questions"]) for t in target["topics"]]
    rng.shuffle(pools)
    while len(picked) < count and any(pools):
        for pool in pools:
            if pool and len(picked) < count:
                picked.append(pool.pop(0))
    return picked


def start(tier: str, target_id: str, difficulty: str, ai_ready: bool, interview: bool = False, rng: random.Random | None = None) -> str:
    if difficulty not in game.DIFFICULTIES:
        raise FightError("Unknown difficulty")
    target, back = _target(tier, target_id)
    if tier == "review" and (target_id != retention.PATROL or not target["topics"]):
        raise FightError("Nothing is due for review today.", 409)
    closed = path.why_closed(tier, target_id, db.cleared())
    if closed:
        raise FightError(closed, 409)

    rules = game.DIFFICULTIES[difficulty]
    questions = _pick_questions(tier, target, rng or random.Random())
    hp = len(questions) * rules["pass_score"]
    state = {
        "mode": "ai" if ai_ready else "self",
        "self_graded": not ai_ready,
        "notice": "" if ai_ready else "No AI model is connected, so you grade your written answers against the rubric. They earn half XP.",
        "title": target["title"],
        "back": back,
        "interview": interview or tier in game.ALWAYS_INTERVIEW,
        "seconds": rules["seconds"],
        "pass_score": rules["pass_score"],
        "followups_max": game.TIERS[tier]["followups"][difficulty],
        "shields": game.SHIELDS.get(tier, 0),
        "hp": hp,
        "hp_max": hp,
        "idx": 0,
        "phase": "answer",
        "asked_at": db.now().isoformat(),
        "questions": [
            {
                **question,
                "exchange": [{"role": "boss", "text": question["q"]}],
                "followups_used": 0,
                "score": None,
                "hit": [],
                "partial": [],
                "wrong_claims": [],
                "feedback": "",
                "self_graded": False,
            }
            for question in questions
        ],
        "result": None,
    }
    return db.create_fight(tier, target_id, difficulty, state)


def _load(fight_id: str) -> dict:
    fight = db.get_fight(fight_id)
    if fight is None:
        raise FightError("Test not found", 404)
    return fight


def _timed(state: dict) -> bool:
    return state.get("interview", True)  # fights begun before Interview Mode existed all had a clock


def _limit(state: dict) -> int:
    """Seconds allowed for the open question."""
    question = state["questions"][min(state["idx"], len(state["questions"]) - 1)]
    return state["seconds"] * (game.REPAIR_TIME_FACTOR if question.get("move") == moves.REPAIR else 1)


def _seconds_left(state: dict) -> int | None:
    if not _timed(state):
        return None
    elapsed = (db.now() - datetime.fromisoformat(state["asked_at"])).total_seconds()
    return max(0, round(_limit(state) - elapsed))


def _timed_out(state: dict) -> bool:
    if not _timed(state):
        return False
    elapsed = (db.now() - datetime.fromisoformat(state["asked_at"])).total_seconds()
    return elapsed > _limit(state) + game.GRACE_SECONDS


def needs_model(fight_id: str) -> bool:
    """Whether the open question is one the model scores."""
    fight = _load(fight_id)
    state = fight["state"]
    return fight["status"] == "active" and state["questions"][state["idx"]].get("move", moves.DEFEND) == moves.DEFEND


def hold(fight_id: str) -> None:
    """Restart the clock on the open question, after an answer was turned away through no fault of the learner."""
    fight = _load(fight_id)
    if fight["status"] == "active":
        fight["state"]["asked_at"] = db.now().isoformat()
        db.save_fight_state(fight_id, fight["state"])


def _scope(fight: dict) -> dict:
    return _target(fight["tier"], fight["target_id"])[0]


async def answer(fight_id: str, text: str, provider: Provider | None, marks: list[int] | None = None) -> dict:
    """`marks` are the lines chosen in a Spot question. A Repair is answered with the whole policy as `text`."""
    fight = _load(fight_id)
    state = fight["state"]
    if fight["status"] != "active" or state["phase"] != "answer":
        raise FightError("This test is not waiting for an answer.", 409)
    question = state["questions"][state["idx"]]
    db.mark_active()
    text = text.strip()
    late = _timed_out(state)

    if question.get("move") == moves.SPOT and marks and not late:
        question.update(moves.grade_spot(question, marks))
        question["exchange"].append({"role": "learner", "text": moves.said(question["marks"]) if question["marks"] else NO_ANSWER})
        return await _close_question(fight, provider)

    if question.get("move") == moves.REPAIR and text and not late:
        return await _repair(fight, question, text, provider)

    if late or not text or question.get("move") == moves.SPOT:
        # Nothing to score. A missed follow-up keeps the score earned so far.
        question["exchange"].append({"role": "learner", "text": NO_ANSWER})
        if question["score"] is None:
            question["score"] = 0
            question["feedback"] = "Time ran out." if late else "No answer given."
        return await _close_question(fight, provider)

    question["exchange"].append({"role": "learner", "text": text})

    if state["mode"] == "self" or provider is None:
        if state["mode"] == "ai":
            state["mode"] = "self"
            state["self_graded"] = True
            state["notice"] = "The AI model stopped answering. You grade your written answers against the rubric for the rest of this test. They earn half XP."
        state["phase"] = "selfgrade"
        db.save_fight_state(fight_id, state)
        return view(_load(fight_id))

    may_follow_up = question["followups_used"] < state["followups_max"]
    try:
        result = await tutor.score(
            provider,
            question,
            question["exchange"],
            tutor.question_source(question, _scope(fight)),
            fight["difficulty"],
            may_follow_up,
        )
    except AIDeclined as exc:
        # Nothing is saved, so the learner can reword the same answer.
        hold(fight_id)
        raise FightError(str(exc), 422) from exc
    except AIError as exc:
        # Keep the fight alive: the learner finishes it by grading themselves.
        state["mode"] = "self"
        state["self_graded"] = True
        state["notice"] = f"{exc} You grade your written answers against the rubric for the rest of this test. They earn half XP."
        state["phase"] = "selfgrade"
        db.save_fight_state(fight_id, state)
        return view(_load(fight_id))

    question.update({key: result[key] for key in ("score", "hit", "partial", "wrong_claims", "feedback")})
    probe = result["score"] < game.PROBE_BELOW or fight["difficulty"] == "hard"
    if may_follow_up and result["followup"] and probe:
        question["followups_used"] += 1
        question["exchange"].append({"role": "boss", "text": result["followup"]})
        state["asked_at"] = db.now().isoformat()
        db.save_fight_state(fight_id, state)
        return view(_load(fight_id))
    return await _close_question(fight, provider)


async def _repair(fight: dict, question: dict, text: str, provider: Provider | None) -> dict:
    """Score a repaired policy. The first one that falls short is told what still goes wrong and gets one more try."""
    try:
        result = moves.grade_repair(question, text)
    except iam_policy.PolicyError as exc:
        # A typing slip is not an answer. Nothing is saved, and the clock keeps running.
        raise FightError(str(exc), 422) from exc
    question.update(result)
    first = question["followups_used"] == 0
    question["exchange"].append({"role": "learner", "text": "First repair." if first else "Second repair."})
    if first and result["score"] < 100:
        question["followups_used"] += 1
        question["exchange"].append({"role": "boss", "text": f"{result['feedback']} You have one more try."})
        fight["state"]["asked_at"] = db.now().isoformat()
        db.save_fight_state(fight["id"], fight["state"])
        return view(_load(fight["id"]))
    return await _close_question(fight, provider)


async def self_grade(fight_id: str, hit: list[int]) -> dict:
    fight = _load(fight_id)
    state = fight["state"]
    if fight["status"] != "active" or state["phase"] != "selfgrade":
        raise FightError("This test is not waiting for a self-grade.", 409)
    question = state["questions"][state["idx"]]
    valid = sorted({i for i in hit if 0 <= i < len(question["rubric"])})
    question.update(hit=valid, partial=[], wrong_claims=[], self_graded=True, score=game.defend_score(len(question["rubric"]), len(valid)))
    question["feedback"] = "Self-graded against the rubric."
    return await _close_question(fight, None)


async def _close_question(fight: dict, provider: Provider | None) -> dict:
    state = fight["state"]
    question = state["questions"][state["idx"]]
    damage = question["score"]
    if fight["tier"] == "review":
        # Every topic must hold up by itself, so a high score on one does not cover for another.
        damage = min(damage, state["pass_score"])
        _reviewed(fight, question)
    state["hp"] = max(0, state["hp"] - damage)
    has_shields = fight["tier"] in game.SHIELDS
    if has_shields and not game.passed(question["score"], fight["difficulty"]):
        state["shields"] -= 1
    state["idx"] += 1
    if fight["tier"] == content.CAPSTONE and state["idx"] < len(state["questions"]):
        # Nobody leaves an attack halfway through, however well it goes.
        state["hp"] = max(1, state["hp"])
    if state["hp"] == 0 or (has_shields and state["shields"] <= 0) or state["idx"] >= len(state["questions"]):
        await _finish(fight, provider)
    else:
        state["phase"] = "answer"
        state["asked_at"] = db.now().isoformat()
        db.save_fight_state(fight["id"], state)
    return view(_load(fight["id"]))


def _reviewed(fight: dict, question: dict) -> None:
    """Settle one topic of a patrol at once, so leaving halfway keeps what was done."""
    topic_id, state = question["topic_id"], fight["state"]
    question["counted"] = topic_id in db.due_reviews()  # not when another patrol got there first
    if not question["counted"]:
        return
    track_id = topic_id.split(".")[0]
    before = retention.by_track().get(track_id)
    if retention.reviewed(topic_id, game.passed(question["score"], fight["difficulty"])):
        now = retention.by_track().get(track_id)
        promoted = bool(now) and now["rank"] != before["rank"]
        state.setdefault("held", []).append(
            {
                "title": content.find_topic(topic_id)["title"],
                "track": content.find_track(track_id)["title"] if promoted else None,
                "rank": now["rank"] if promoted else None,
            }
        )


def _self_graded(state: dict, question: dict) -> bool:
    # Fights from before each question recorded this were graded one way throughout.
    return question.get("self_graded", state["self_graded"])


def _open(state: dict, question: dict) -> bool:
    """Whether the learner has seen every point already, by grading themselves or by being told what a Repair got wrong."""
    return _self_graded(state, question) or question.get("move") == moves.REPAIR


def _said(question: dict) -> str:
    """The learner's side of one question, without the times they had nothing to say."""
    return "\n\n".join(t["text"] for t in question["exchange"] if t["role"] == "learner" and t["text"] not in _SILENCE)


def _in_words(question: dict) -> bool:
    return question.get("move", moves.DEFEND) == moves.DEFEND and bool(_said(question))


def _growth(fight: dict) -> dict:
    """For the moment a topic is checked off: where the learner started, their best answer, and what they turned around."""
    topic_id = fight["target_id"]
    asked = [q for q in fight["state"]["questions"] if q["score"] is not None and _in_words(q)]
    best = max(asked, key=lambda q: q["score"], default=None)
    started, turned = spar.beginnings(topic_id)
    if started is None:
        first = db.first_fight("topic", topic_id)
        if first and first["id"] != fight["id"]:
            question = next((q for q in first["state"]["questions"] if _in_words(q)), None)
            started = question and {"question": question["q"], "answer": _said(question)}
    return {
        "first": started,
        "best": best and {"question": best["q"], "answer": _said(best), "score": best["score"]},
        "turned_around": turned,
    }


async def _finish(fight: dict, provider: Provider | None) -> None:
    state = fight["state"]
    tier, target_id, difficulty = fight["tier"], fight["target_id"], fight["difficulty"]
    questions = state["questions"]
    asked = questions[: state["idx"]]
    won = state["hp"] == 0
    # An early win is judged on what was asked. After a defeat, questions never reached count as zero.
    average = sum(q["score"] for q in asked) / (len(asked) if won else len(questions))
    stars = game.stars(average, won)
    self_graded = sum(_self_graded(state, q) for q in asked) / len(asked)
    value = game.fight_xp(tier, difficulty, average, won, self_graded, _timed(state))

    new = tier == "topic" and won and target_id not in path.checked_off(db.cleared())
    growth = _growth(fight) if new else None

    xp_before = db.total_xp()
    if tier == "review":
        value = awarded = sum(
            game.fight_xp(tier, difficulty, q["score"], True, _self_graded(state, q), _timed(state))
            for q in asked
            if q["counted"] and game.passed(q["score"], difficulty)
        )
    else:
        awarded = game.xp_to_award(value, db.best_xp_value(tier, target_id))
        # Passing a module test checks off its topics, so they come back for review too.
        checked = [target_id] if tier == "topic" else [t["id"] for t in _scope(fight)["topics"]] if tier == "module" else []
        for topic_id in checked if won else []:
            retention.begin(topic_id)
    db.add_xp(awarded, f"{tier} fight", fight["id"])
    before, after = game.player_summary(xp_before), game.player_summary(xp_before + awarded)

    gaps = []
    cleared = db.cleared()
    for q in asked:
        missed = [point for i, point in enumerate(q["rubric"]) if i not in q["hit"]]
        if not missed:
            continue
        topic = content.find_topic(q["topic_id"]) if q.get("topic_id") else None
        tested = [i for i in topic["ideas"] if i["id"] in q.get("ideas", [])] if topic else []
        gaps.append(
            {
                "question": q["q"],
                "missed": missed,
                "shown": won or _open(state, q),
                "topic": {"title": topic["title"], "href": content.topic_href(topic)} if topic else None,
                "ideas": [i["title"] for i in tested],
                "spar": bool(topic and topic["ideas"] and not path.why_closed("topic", topic["id"], cleared)),
            }
        )
        if tested and not won and not game.passed(q["score"], difficulty):
            spar.bring_back(topic["id"], [i["id"] for i in tested])

    summary = ""
    if provider is not None and state["mode"] == "ai" and tier in ("module", "track", content.CAPSTONE):
        try:
            summary = await tutor.debrief(
                provider,
                [
                    {"question": q["q"], "score": q["score"], "missed": [p for i, p in enumerate(q["rubric"]) if i not in q["hit"]]}
                    for q in asked
                ],
            )
        except AIError:
            summary = ""

    state["phase"] = "done"
    state["result"] = {
        "won": won,
        "average": round(average),
        "stars": stars,
        "verdict": "understood" if won and average >= 80 else "shaky" if won else "not_yet",
        "xp_value": value,
        "xp_awarded": awarded,
        "level_before": before["level"],
        "level_after": after["level"],
        "held": state.get("held", []),
        "gaps": gaps,
        "summary": summary,
        "growth": growth,
    }
    db.finish_fight(fight["id"], state, "won" if won else "lost", round(average), stars, value)


def _next_topic(fight: dict) -> dict | None:
    """Where the path goes after a win. Worked out when shown, so a page opened later is not out of date."""
    if fight["status"] != "won" or fight["tier"] not in ("topic", "module"):
        return None
    track = path.standing(db.cleared()).get(fight["target_id"].split(".")[0])
    topic = content.find_topic(track["current"]) if track and track["current"] else None
    return {"title": topic["title"], "href": content.topic_href(topic)} if topic else None


def _closed(question: dict, won: bool, reveal: bool) -> dict:
    """A question that has been answered. The missed points are the answers to a rematch, so they wait for a win.

    `reveal` is for a win, and for points the learner has already been shown.
    """
    rubric, hit, partial = question["rubric"], question["hit"], question.get("partial", [])
    return {
        "exchange": question["exchange"],
        "score": question["score"],
        "feedback": question["feedback"],
        "rubric": rubric if reveal else [rubric[i] for i in hit],
        "hit": hit if reveal else list(range(len(hit))),
        "partial": partial if reveal else [],
        "missed": len(rubric) - len(hit),
        "halfway": len(partial),
        "wrong_claims": question.get("wrong_claims", []),
        "exhibit": question.get("exhibit"),
        "spotted": moves.spotted(question, reveal) if question.get("move") == moves.SPOT else None,
        "repaired": question.get("repaired"),
        "solution": question.get("solution") if won else None,
    }


def view(fight: dict) -> dict:
    """What the arena shows. A rubric is revealed only once its question is closed or being self-graded."""
    state = fight["state"]
    done = state["phase"] == "done"
    questions = state["questions"]
    current = None
    if not done:
        q = questions[state["idx"]]
        current = {
            "exchange": q["exchange"],
            "is_followup": q["followups_used"] > 0 and state["phase"] == "answer",
            "rubric": q["rubric"] if state["phase"] == "selfgrade" else None,
            "move": q.get("move", moves.DEFEND),
            "exhibit": q.get("exhibit"),
            "repair": moves.to_repair(q) if q.get("move") == moves.REPAIR else None,
            "to_find": len(q["problems"]) if q.get("move") == moves.SPOT else 0,
        }
    closed = questions if done else questions[: state["idx"]]
    won = fight["status"] == "won"
    result = state["result"]
    if result:
        result = {**result, "gaps": [gap if gap.get("shown", won or state["self_graded"]) else {**gap, "missed": []} for gap in result["gaps"]]}
    return {
        "id": fight["id"],
        "tier": fight["tier"],
        "target_id": fight["target_id"],
        "difficulty": fight["difficulty"],
        "status": fight["status"],
        "mode": state["mode"],
        "notice": state["notice"],
        "title": state["title"],
        "back": state["back"],
        "interview": _timed(state),
        "seconds": _limit(state),
        "seconds_left": 0 if done else _seconds_left(state),
        "pass_score": state["pass_score"],
        "shields": state["shields"],
        "shields_max": game.SHIELDS.get(fight["tier"], 0),
        "hp": state["hp"],
        "hp_max": state["hp_max"],
        "idx": state["idx"],
        "total": len(questions),
        "phase": state["phase"],
        "current": current,
        "history": [_closed(q, won, won or _open(state, q)) for q in closed if q["score"] is not None],
        "result": result,
        "next": _next_topic(fight) if done else None,
    }
