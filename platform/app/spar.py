"""Spars: the tutor interviews the learner on one topic, corrects them, and asks again.

The model judges each message and writes the reply. This module keeps the rules a
learner's progress depends on, so a generous model cannot bend them:

    an idea is unseen until an answer touches it, then shaky
    it turns clear only on a later question, and never on a wrong answer
    questions the learner asks never change an idea

There is one Spar per topic. It has no score, no clock and no end, and it picks up
where it stopped. Nothing is saved until the tutor has replied.
"""

from __future__ import annotations

import content
import db
import tutor
from ai.providers import AIDeclined, AIError, Provider

MAX_TEXT = 4000


class SparError(Exception):
    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


def _topic(topic_id: str) -> dict:
    topic = content.find_topic(topic_id)
    if topic is None:
        raise SparError("Topic not found", 404)
    if not topic["ideas"]:
        raise SparError("This topic cannot be practised yet.", 409)
    return topic


def _load(topic: dict) -> dict:
    return db.get_spar(topic["id"]) or {
        "question": topic["opener"],
        "struggles": 0,  # answers in a row that were wrong, or that the learner could not give
        "ideas": {},  # idea id -> clarity, missed, first and best answer
        "turns": [{"role": "tutor", "question": topic["opener"]}],
    }


def _clarity(state: dict, idea_id: str) -> str:
    return state["ideas"].get(idea_id, {}).get("clarity", "unseen")


def view(topic_id: str) -> dict:
    topic = _topic(topic_id)
    return _view(topic, _load(topic))


def _view(topic: dict, state: dict) -> dict:
    ideas = [{"id": i["id"], "title": i["title"], "clarity": _clarity(state, i["id"])} for i in topic["ideas"]]
    clear = sum(i["clarity"] == "clear" for i in ideas)
    return {
        "topic_id": topic["id"],
        "ideas": ideas,
        # Most ideas are clear, so it is worth taking the test.
        "ready": clear * 3 >= len(ideas) * 2,
        "turns": state["turns"],
    }


async def reply(topic_id: str, text: str, seen_turns: int, provider: Provider | None) -> dict:
    """Send the learner's message and return the Spar with the tutor's reply added.

    `seen_turns` is how many turns the learner could see. It stops a message sent
    twice, or from an old tab, from being judged against a question it did not answer.
    """
    topic = _topic(topic_id)
    text = text.strip()
    if not text:
        raise SparError("Write something first. A guess is fine.")
    if len(text) > MAX_TEXT:
        raise SparError(f"Keep it under {MAX_TEXT} characters.")
    if provider is None:
        raise SparError("Practice needs an AI model. Connect one in Settings.", 503)
    state = _load(topic)
    _same_place(state, seen_turns)

    ideas = [
        {
            **idea,
            "clarity": _clarity(state, idea["id"]),
            "got_wrong_earlier": state["ideas"].get(idea["id"], {}).get("missed", False),
            "lost_on_in_a_fight": idea["id"] in state.get("lost_on", []),
        }
        for idea in topic["ideas"]
    ]
    try:
        result = await tutor.spar_reply(provider, topic, ideas, state["turns"], state["question"], state["struggles"], text)
    except AIDeclined as exc:
        raise SparError(str(exc), 422) from exc
    except AIError as exc:
        raise SparError(f"{exc} Nothing was lost. Send it again when you are ready.", 502) from exc

    state = _load(topic)
    _same_place(state, seen_turns)  # the model takes seconds, and another tab may have moved on
    changed = _apply(state, topic, result, text)
    state["question"] = result["question"] or state["question"]
    state["turns"] += [
        {"role": "learner", "text": text},
        {
            "role": "tutor",
            **{key: result[key] for key in ("kind", "verdict", "right", "wrong", "fact", "beyond_page")},
            "question": state["question"],
            **changed,
        },
    ]
    db.save_spar(topic["id"], state)
    db.mark_active()
    return _view(topic, state)


def _same_place(state: dict, seen_turns: int) -> None:
    if len(state["turns"]) != seen_turns:
        raise SparError("This conversation has moved on since you opened it. Reload the page.", 409)


def _apply(state: dict, topic: dict, result: dict, text: str) -> dict:
    """Move ideas according to one answer. Returns the ideas that turned clear, for the learner to see."""
    changed: dict = {"cleared": [], "turned_around": []}
    if result["kind"] == "question":
        return changed
    stuck = result["kind"] == "stuck"
    wrong = result["verdict"] == "wrong"
    state["struggles"] = state["struggles"] + 1 if stuck or wrong else 0
    for idea in topic["ideas"]:
        shown = result["ideas"].get(idea["id"])
        if shown is None:
            continue
        saved = state["ideas"].get(idea["id"])
        understood = shown == "understood" and not wrong and not stuck
        if saved is None:
            # First sight of this idea: shaky however good the answer, until it is used again.
            state["ideas"][idea["id"]] = {"clarity": "shaky", "missed": not understood, "first": text, "best": text if understood else ""}
        elif not understood:
            saved.update(clarity="shaky", missed=True)
        else:
            if saved["clarity"] != "clear":
                changed["cleared"].append(idea["title"])
                if saved["missed"]:
                    changed["turned_around"].append(idea["title"])
            saved.update(clarity="clear", best=text)
            state["lost_on"] = [i for i in state.get("lost_on", []) if i != idea["id"]]
    return changed


def bring_back(topic_id: str, idea_ids: list[str]) -> None:
    """A lost fight showed these ideas are not solid. The next Spar takes them first."""
    topic = _topic(topic_id)
    state = _load(topic)
    for idea_id in idea_ids:
        if _clarity(state, idea_id) == "clear":
            state["ideas"][idea_id].update(clarity="shaky", missed=True)
    state["lost_on"] = list(dict.fromkeys([*state.get("lost_on", []), *idea_ids]))
    db.save_spar(topic_id, state)


def beginnings(topic_id: str) -> tuple[dict | None, list[dict]]:
    """The learner's first answer in this topic's Spar, and the ideas they had wrong first and right later."""
    topic, state = content.find_topic(topic_id), db.get_spar(topic_id)
    if topic is None or state is None:
        return None, []
    first = None
    turns = state["turns"]
    for asked, said, reply in zip(turns[::2], turns[1::2], turns[2::2]):
        if reply["kind"] == "answer":
            first = {"question": asked["question"], "answer": said["text"]}
            break
    ideas = [(idea, state["ideas"].get(idea["id"], {})) for idea in topic["ideas"]]
    turned = [
        {"title": idea["title"], "first": saved["first"], "best": saved["best"]}
        for idea, saved in ideas
        if saved.get("clarity") == "clear" and saved.get("missed")
    ]
    return first, turned
