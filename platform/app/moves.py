"""Moves: what a question asks the learner to do with its Exhibit.

Defend is answered in words and judged by the model. Every other move is scored
here by rules the content ships, so it needs no model. Nothing here executes
what a learner submits.
"""

from __future__ import annotations

import re

import game
import iam_policy

DEFEND = "defend"
SPOT = "spot"
REPAIR = "repair"
# The order a topic's test asks in: find it first, talk about it last.
ORDER = (SPOT, REPAIR, DEFEND)

LANGUAGES = ("json", "yaml", "python", "javascript", "hcl", "dockerfile", "bash", "http", "diff", "text")
MAX_EXHIBIT_LINES = 40


class MoveError(ValueError):
    """The question is written wrongly. The loader adds which file it is in."""


def _require(cond: bool, message: str) -> None:
    if not cond:
        raise MoveError(message)


def markable(line: str) -> bool:
    """Lines holding only brackets or nothing cannot be the problem, so they cannot be marked."""
    return bool(re.search(r"\w", line))


def exhibit(raw: dict | None) -> dict | None:
    if not raw:
        return None
    _require(isinstance(raw, dict) and bool(raw.get("title")) and bool(raw.get("text")), "`exhibit` needs `title` and `text`")
    language = raw.get("language", "text")
    _require(language in LANGUAGES, f"exhibit language must be one of {LANGUAGES}")
    text = str(raw["text"]).strip("\n")
    _require(len(text.split("\n")) <= MAX_EXHIBIT_LINES, f"an exhibit has at most {MAX_EXHIBIT_LINES} lines")
    return {"title": str(raw["title"]).strip(), "language": language, "text": text}


def build(raw: dict) -> dict:
    """The parts of a question that depend on its move, checked: move, exhibit, rubric and what scoring needs."""
    move = raw.get("move", DEFEND)
    _require(move in ORDER, f"move must be one of {ORDER}")
    shown = exhibit(raw.get("exhibit"))
    if move == DEFEND:
        rubric = [str(point).strip() for point in raw.get("rubric") or []]
        _require(len(rubric) >= 2, "needs at least 2 rubric points")
        return {"move": move, "exhibit": shown, "rubric": rubric}

    _require(shown is not None, f"a {move} question needs an `exhibit`")
    if move == REPAIR:
        requests = _requests(raw, shown["text"])
        return {
            "move": move,
            "exhibit": shown,
            "policy": raw["policy"],
            "requests": requests,
            "solution": str(raw["solution"]).strip("\n"),
            "rubric": [f"{'Works' if r['allow'] else 'Refused'}: {r['what']}" for r in requests],
        }
    problems = _problems(raw.get("problems") or [], shown["text"])
    return {"move": move, "exhibit": shown, "problems": problems, "rubric": [p["why"] for p in problems]}


def _problems(raw: list, text: str) -> list[dict]:
    """Authors quote the faulty text. Line numbers are worked out here, so editing an exhibit cannot misplace them."""
    _require(bool(raw), "a spot question needs `problems`")
    lines = text.split("\n")
    out, taken = [], set()
    for item in raw:
        _require(isinstance(item, dict) and bool(item.get("find")) and bool(item.get("why")), "a problem needs `find` and `why`")
        find = str(item["find"]).strip("\n")
        _require(text.count(find) == 1, f"`find` must match the exhibit exactly once: {find!r}")
        first = text[: text.index(find)].count("\n") + 1
        span = [n for n in range(first, first + find.count("\n") + 1) if markable(lines[n - 1])]
        _require(bool(span) and not taken & set(span), "problems must be on different lines that can be marked")
        taken |= set(span)
        out.append({"lines": span, "why": " ".join(str(item["why"]).split())})
    return out


def grade_spot(question: dict, marks: list[int]) -> dict:
    """Any line of a problem finds it. A mark on a line that is fine costs points, so marking everything does not pay."""
    lines = question["exhibit"]["text"].split("\n")
    marks = sorted({n for n in marks if 1 <= n <= len(lines) and markable(lines[n - 1])})
    problems = question["problems"]
    found = [i for i, p in enumerate(problems) if set(p["lines"]) & set(marks)]
    wrong = [n for n in marks if not any(n in p["lines"] for p in problems)]
    feedback = f"You found {len(found)} of {len(problems)}."
    if wrong:
        feedback += f" {_lines(wrong)} {'is' if len(wrong) == 1 else 'are'} fine as written."
    return {
        "score": game.spot_score(len(problems), len(found), len(wrong)),
        "hit": found,
        "marks": marks,
        "wrong_marks": wrong,
        "feedback": feedback,
    }


def _lines(numbers: list[int]) -> str:
    if len(numbers) == 1:
        return f"Line {numbers[0]}"
    return f"Lines {', '.join(map(str, numbers[:-1]))} and {numbers[-1]}"


def said(marks: list[int]) -> str:
    return f"{_lines(marks)} marked."


def spotted(question: dict, reveal: bool) -> dict:
    """How a closed Spot question's lines are coloured. Problems the learner missed stay hidden until `reveal`."""
    problems = question["problems"]
    found = [n for i in question["hit"] for n in problems[i]["lines"]]
    return {
        "found": found,
        "missed": [n for p in problems for n in p["lines"] if n not in found] if reveal else [],
        "wrong": question.get("wrong_marks", []),
    }


# ── Repair ────────────────────────────────────────────────────────────────────

def _requests(raw: dict, text: str) -> list[dict]:
    """The requests a repaired policy is tried against. The shipped solution must pass and the exhibit must not."""
    kind = raw.get("policy")
    _require(kind in iam_policy.KINDS, f"a repair question needs `policy`, one of {iam_policy.KINDS}")
    _require(bool(raw.get("solution")), "a repair question needs a `solution`")
    out = []
    for item in raw.get("requests") or []:
        _require(isinstance(item, dict) and bool(item.get("what")) and item.get("must") in ("allow", "deny"), "a request needs `what`, and `must: allow` or `must: deny`")
        try:
            asked = iam_policy.request(item, kind)
        except iam_policy.PolicyError as exc:
            raise MoveError(str(exc)) from exc
        out.append({"what": " ".join(str(item["what"]).split()), "allow": item["must"] == "allow", "request": asked})
    _require(len({r["allow"] for r in out}) == 2, "a repair question needs a request that must be allowed and one that must be denied")
    question = {"policy": kind, "requests": out}
    try:
        _require(not all(_verdicts(question, text)), "the exhibit already passes every request")
        _require(all(_verdicts(question, str(raw["solution"]))), "the solution does not pass every request")
    except iam_policy.PolicyError as exc:
        raise MoveError(str(exc)) from exc
    return out


def _verdicts(question: dict, text: str) -> list[bool]:
    """For each request, whether the policy does what it must. Raises PolicyError when that cannot be judged."""
    statements = iam_policy.parse(text, question["policy"])
    known = {key for r in question["requests"] for key in r["request"]["context"]}
    unknown = iam_policy.keys_used(statements) - known
    if unknown:
        raise iam_policy.PolicyError(f"This exercise has no value for {sorted(unknown)[0]}, so it cannot judge that condition. Try another way.")
    return [iam_policy.allows(statements, r["request"]) == r["allow"] for r in question["requests"]]


def grade_repair(question: dict, text: str) -> dict:
    """Judged by behaviour, so any policy that lets the right requests through and stops the wrong ones is a full score."""
    verdicts = _verdicts(question, text)
    before = _verdicts(question, question["exhibit"]["text"])
    requests = question["requests"]
    broken = [r["what"] for r, ok in zip(requests, verdicts) if r["allow"] and not ok]
    exposed = [r["what"] for r, ok in zip(requests, verdicts) if not r["allow"] and not ok]
    allowed = sum(r["allow"] for r in requests)
    fixed = any(now and not then for now, then in zip(verdicts, before))
    score = game.repair_score(1 - len(broken) / allowed, 1 - len(exposed) / (len(requests) - allowed)) if fixed else 0
    notes = []
    if exposed:
        notes.append(f"Still possible: {_listed(exposed)}")
    if broken:
        notes.append(f"No longer works: {_listed(broken)}")
    return {
        "score": score,
        "hit": [i for i, ok in enumerate(verdicts) if ok],
        "repaired": text,
        "feedback": " ".join(notes) or "Everything that should work does, and everything else is refused.",
    }


def _listed(items: list[str]) -> str:
    return "; ".join(item.rstrip(".") for item in items) + "."


def to_repair(question: dict) -> dict:
    """What the learner is told before fixing it: what must keep working, and how many requests must be stopped."""
    return {
        "must_work": [r["what"] for r in question["requests"] if r["allow"]],
        "must_stop": sum(not r["allow"] for r in question["requests"]),
        "text": question.get("repaired") or question["exhibit"]["text"],
    }
