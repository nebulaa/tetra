"""Quick checks: three multiple-choice questions that ask whether a topic is already known.

Passing one is not proof. It checks nothing off and earns nothing; it only opens the
topic early, so its test, which is proof, can be taken. One file per track in
`content/quiz/`, where the right answer is written first, then two wrong ones, then why.
"""

from __future__ import annotations

import hashlib

import content
import db

QUESTIONS = 3
QUIZ_DIR = content.CONTENT_DIR.parent / "quiz"


def _load() -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for file in sorted(QUIZ_DIR.glob("*.txt")):
        topic_id = ""
        for line in file.read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                topic_id = f"{file.stem}.{line[3:].strip()}"
                out[topic_id] = []
            elif line.strip() and not line.startswith("#"):
                question, *options, why = [part.strip() for part in line.split("|")]
                if not topic_id or len(options) != 3 or len(set(options)) != 3 or not why:
                    raise content.ContentError(f"{file.name}: needs a question, the right answer and two wrong ones and a reason: {line}")
                out[topic_id].append({"q": question, "right": options[0], "options": options, "why": why})
    for topic_id, questions in out.items():
        if content.find_topic(topic_id) is None or len(questions) != QUESTIONS:
            raise content.ContentError(f"quiz {topic_id}: unknown topic, or not {QUESTIONS} questions")
    return out


QUIZZES = _load()


def _shuffled(options: list[str]) -> list[str]:
    """The same order every time, with the right answer not always first."""
    return sorted(options, key=lambda text: hashlib.sha256(text.encode()).digest())


def view(topic_id: str) -> dict:
    questions = QUIZZES.get(topic_id, [])
    return {
        "questions": [{"q": q["q"], "options": _shuffled(q["options"])} for q in questions],
        "taken": db.quick_check(topic_id) is not None,
        "passed": db.quick_check(topic_id) is True,
    }


def mark(topic_id: str, index: int, answer: str) -> dict:
    """Said straight after each answer: whether it was right, the right one, and why."""
    question = QUIZZES[topic_id][index]
    return {"right": answer == question["right"], "answer": question["right"], "why": question["why"]}


def grade(topic_id: str, answers: list[str]) -> dict:
    """An empty or missing answer is "I don't know". All must be right to pass."""
    questions = QUIZZES[topic_id]
    correct = sum(answer == q["right"] for q, answer in zip(questions, answers))
    passed = correct == len(questions)
    db.save_quick_check(topic_id, passed)
    return {"correct": correct, "total": len(questions), "passed": passed}
