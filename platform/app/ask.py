"""Ask: the tutor on any question, on its own page.

It is grounded in three things: what Tetra does, the map of its tracks and topics,
and the pages of the topics the question is about. It never sees check answers,
rubrics, test questions or quick-check files. Nothing is stored.
"""

from __future__ import annotations

import math
import re
from typing import AsyncIterator

import content
import db
import names
import path
import player
import tutor
import workshop
from ai.providers import Provider

MAX_QUESTION = 4000
HISTORY_TURNS = 8
MAX_LESSONS = 2
LESSON_BUDGET = 8000

_SYSTEM = """You are {tutor}, the tutor in Tetra, an app for learning cybersecurity. {learner}The learner is on the Ask page, where they can ask about Tetra, about its lessons, or about anything they want to learn.

- About Tetra: rely only on "About Tetra" and "The map" below. Never invent a feature, page, track or lesson. If Tetra does not have it, say so.
- About something a lesson covers: teach from the lesson text below, name the lesson and link it.
- About anything else: answer from your general knowledge, and say in a few words that Tetra's lessons do not cover it. If you are not sure, say so. For a security or technology subject with no lesson, you may mention that the Workshop can write one.
- When you link to a page of Tetra, use a markdown link with a path exactly as given below, for example [title](/track/cloud/iam/policy-evaluation). Do not write any other path.
- The learner is tested on the lessons. If they give you a question from a test, a quick check or practice, help them understand the idea and reason towards it. Do not write the answer to hand in, and do not pick the option for them.
- Explain mechanisms and defences. Do not give exploit payloads, filter-evasion strings or help attacking systems the learner does not own.
- Be plain, precise and short unless asked for depth. Format with paragraphs, lists, **bold** and code fences. Do not use headings that start with a single #.

# About Tetra
{about}

# The map
{map}{lessons}"""

ABOUT = """Tetra is a local web app for learning security. It runs on the learner's own computer, has one learner and no login.
- Home (/): the topic to practise next, and progress through every track.
- Track page (/track/<track>): the track's topics as a mind map (a list on a phone), its module tests and final test. Every track is open from the start. Foundations is the suggested first one.
- Topic page: a summary, a deep dive, links to free sources, and check questions for the learner to try. It opens with a three-question quick check; all three right opens the topic's test early.
- Practice (the topic's address plus /spar): the tutor teaches by asking, says plainly what was wrong, then asks something harder. Nothing is scored. It needs a model.
- Drill (the topic's address plus /drill): four to ten small exercises marked at once: timed multiple choice, putting steps in order, typing a command in a pretend terminal, and answering about a passage in your own words. Missed ones come back at the end. It pays 10 XP once a day for each topic and works without a model.
- Tests: a topic test (up to 3 questions), a module test (up to 5), a final test per track, and a capstone across the four tracks. A topic's test opens when the topics it needs are checked off; reading and practice are always open. The model scores written answers against a rubric; with no model the learner grades themselves for half XP. Some questions ask to mark faulty lines or repair an IAM policy, and need no model. Difficulty is easy, normal or hard. Interview mode adds a timer.
- Reviews: a checked-off topic comes back after 3, 10 and 31 days, then every two months. XP and level show how much was done; a track's rank shows what is still remembered.
- Range (/range): attack a pretend support assistant with a ticket, limit its tools, and attack again. Optional, no XP.
- Workshop (/workshop): name a security or technology topic and the model writes a lesson with practice and a test. Not part of any track.
- Settings (/settings): connect a model with the learner's own API key (Claude, GPT, Gemini, OpenRouter, DeepSeek, Ollama, custom or mock) and a fallback model for when it does not answer, set names, difficulty and interview mode, download or restore progress, and set up backups.
- Ask (/ask, this page): questions and answers. The conversation is not saved and counts for nothing."""


def _map() -> str:
    """Every track and topic, as compactly as a link can still be written from it."""
    done = path.checked_off(db.cleared())
    lines = ["A topic's page is its module's path followed by the name in brackets. ✓ means the learner passed its test."]
    for track in content.TRACKS:
        if track["status"] != "live":
            lines.append(f"\n{track['title']}: planned, no lessons yet.")
            continue
        lines.append(f"\n{track['title']} (/track/{track['id']})")
        for module in track["modules"]:
            topics = "; ".join(f"{'✓ ' if t['id'] in done else ''}{t['title']} [{t['slug']}]" for t in module["topics"])
            lines.append(f"- {module['title']} (/track/{track['id']}/{module['slug']}/): {topics}")
    written = [item for item in workshop.listing() if item["status"] == "ready"]
    if written:
        lines.append("\nWorkshop lessons the learner asked for")
        lines.extend(f"- {item['title']} (/workshop/{item['slug']})" for item in written)
    summary = player.summary()
    step = summary["next"]
    lines.append(f"\nTetra suggests next: {step['title']} ({step['href']}). Reviews due today: {summary['reviews_due']}.")
    return "\n".join(lines)


# Words that say nothing about which lesson is meant.
_STOP = frozenset(
    """
    a about after all also am an and any are as at be been before being best between both but by can could
    did difference do does doing done each example explain few find first for from get give good had has
    have help how i if in into is it its just know learn learning lesson like make me mean means mine more
    most much my need new next no not now of on one only or other our out over please same security should
    show so some start study such teach tell test tetra than that the their them then there these they
    thing this those to too topic track two understand up use used using very want was way we well were
    what when where which while who why will with work works would you your
    """.split()
)


# Short names learners type for what a lesson's title may spell out.
_SHORT = {"xss": "cross site scripting", "sqli": "sql injection", "k8s": "kubernetes", "authn": "authentication", "authz": "authorization"}


def _words(text: str) -> set[str]:
    found = set()
    said = re.findall(r"[a-z0-9]+", text.lower())
    for word in said + [full for short in said for full in _SHORT.get(short, "").split()]:
        if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        if len(word) > 1 and word not in _STOP:
            found.add(word)
    return found


def _topics() -> list[dict]:
    lessons = (content.find_topic(item["id"]) for item in workshop.listing() if item["status"] == "ready")
    return content.all_topics() + [topic for topic in lessons if topic]


def _match(text: str) -> list[dict]:
    """The topics a message is about, best first. Rare words count for more than common ones."""
    asked = _words(text)
    if not asked:
        return []
    fields = []
    for topic in _topics():
        title = _words(f"{topic['title']} {topic['slug']}")
        ideas = _words(" ".join(f"{i['title']} {i['id']}" for i in topic["ideas"]))
        fields.append((topic, title, ideas, _words(topic["summary"])))
    counts = {word: sum(word in title | ideas | summary for _, title, ideas, summary in fields) for word in asked}
    rarity = {word: math.log(len(fields) / count) for word, count in counts.items() if count}

    scored = []
    for topic, title, ideas, summary in fields:
        score = sum(
            weight * (3 if word in title else 1.5 if word in ideas else 1 if word in summary else 0)
            for word, weight in rarity.items()
        )
        # One passing mention of a word is not enough: the title must share one, or several words must agree.
        in_title = any(rarity.get(word, 0) >= 2 for word in asked & title)
        if in_title or len(asked & (ideas | summary)) >= 3:
            scored.append((score, topic))
    scored.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    if not scored:
        return []
    # A second lesson only when it is nearly as close as the first.
    return [topic for score, topic in scored[:MAX_LESSONS] if score >= scored[0][0] * 0.6]


def lessons_for(question: str, history: list[dict]) -> list[dict]:
    """A follow-up such as "give me an example" keeps the lesson of the question before it."""
    earlier = [turn["content"] for turn in reversed(history) if turn["role"] == "user"]
    for text in [question, *earlier]:
        found = _match(text)
        if found:
            return found
    return []


def _lesson_text(topic: dict, budget: int) -> str:
    # The page without its check questions: those come with model answers.
    parts = [f"## {topic['title']} ({content.topic_href(topic)})", topic["summary"], topic["explanation"]]
    return tutor._clip("\n\n".join(p for p in parts if p), budget)


def system_prompt(question: str, history: list[dict]) -> str:
    found = lessons_for(question, history)
    lessons = ""
    if found:
        budget = LESSON_BUDGET // len(found)
        lessons = "\n\n# Lessons that match this message\n" + "\n\n".join(_lesson_text(t, budget) for t in found)
    return _SYSTEM.format(tutor=names.get()["tutor"], learner=tutor._learner_line(), about=ABOUT, map=_map(), lessons=lessons)


def recent(history: list[dict]) -> list[dict]:
    """The last few turns, each cut to the length of a question, starting with one of the learner's."""
    turns = [
        {"role": turn["role"], "content": turn["content"][:MAX_QUESTION]}
        for turn in history
        if turn.get("role") in ("user", "assistant") and isinstance(turn.get("content"), str) and turn["content"].strip()
    ][-HISTORY_TURNS:]
    while turns and turns[0]["role"] != "user":
        turns.pop(0)
    return turns


async def stream(provider: Provider, question: str, history: list[dict]) -> AsyncIterator[str]:
    turns = recent(history)
    async for text in provider.stream(system_prompt(question, turns), [*turns, {"role": "user", "content": question}]):
        yield text
