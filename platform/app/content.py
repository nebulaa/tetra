"""Curriculum loaded from the content tree.

    content/company.yaml                                 the names an Exhibit may use
    content/capstone.yaml                                the Capstone across all Tracks
    content/tracks/<track>/track.yaml
    content/tracks/<track>/<nn-module>/module.yaml
    content/tracks/<track>/<nn-module>/<nn-topic>.md     YAML frontmatter + markdown explanation

Ids come from the paths with the numeric prefix dropped: track `cloud`, module
`cloud.iam`, topic `cloud.iam.policy-evaluation`. The tree is validated at
import so a broken file stops the app instead of surfacing mid-fight.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

import yaml

import company
import db
import moves
import sheets

CONTENT_DIR = Path(os.environ.get("CONTENT_DIR", Path(__file__).parent.parent / "content")) / "tracks"

COMPANY = company.load(CONTENT_DIR.parent / "company.yaml")

LEVELS = ("beginner", "intermediate", "advanced", "architect")
RESOURCE_TYPES = ("doc", "video", "lab", "paper", "tool")
MIN_CHECKS = 2
MIN_BOSS_QUESTIONS = 3
MIN_IDEAS, MAX_IDEAS = 4, 7
MIN_MODULE_QUESTIONS = 2
MIN_TRACK_SCENARIOS = 3

_PREFIX = re.compile(r"^\d+-")
_SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
_URL = re.compile(r"https?://|/(?![/\\])")


class ContentError(ValueError):
    pass


# Lessons the learner asked for. They are topics that live in Progress instead of the content tree.
WORKSHOP = "workshop"
# The tier and the id of the one Test that belongs to no Track.
CAPSTONE = "capstone"
# What building a topic raises when its parts are missing or of the wrong kind.
UNUSABLE = (ContentError, AttributeError, KeyError, TypeError)


def _read_yaml(text: str):
    """`yaml.safe_load`, through libyaml where it is there. The whole tree is read at startup, and that is several times faster."""
    return yaml.load(text, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))


def _slug(name: str) -> str:
    return _PREFIX.sub("", name)


def _require(cond: bool, where: Path | str, message: str) -> None:
    if not cond:
        raise ContentError(f"{where}: {message}")


def _questions(raw: list, where: Path | str, prefix: str, topic_id: str | None = None, ideas: list[dict] | None = None) -> list[dict]:
    """`ideas` are the topic's; a question may name the ones it tests."""
    known = {idea["id"] for idea in ideas or []}
    out = []
    for index, item in enumerate(raw or [], start=1):
        _require(isinstance(item, dict) and item.get("q"), where, f"question {index} needs `q`")
        try:
            parts = moves.build(item)
        except moves.MoveError as exc:
            raise ContentError(f"{where}: question {index}: {exc}") from exc
        if item.get("exhibit"):
            unknown = company.strangers(json.dumps(item), COMPANY)
            _require(not unknown, where, f"{', '.join(unknown)} is not in company.yaml")
        tests = [str(i) for i in item.get("ideas") or []]
        _require(set(tests) <= known, where, f"question {index} names an idea this topic does not have")
        out.append(
            {
                # Learners' records use this id, so new questions go at the end of the list.
                "id": f"{prefix}#{index}",
                "ideas": tests,
                "topic_id": item.get("topic") or topic_id,
                "q": str(item["q"]).strip(),
                **parts,
                "followups": [str(f).strip() for f in item.get("followups") or []],
            }
        )
    return out


def _ideas(meta: dict, where: Path | str) -> list[dict]:
    """The steps a Spar follows, in order. A topic without any cannot be Sparred yet."""
    raw = meta.get("ideas") or []
    if not raw:
        _require(not meta.get("opener"), where, "`opener` needs `ideas`")
        return []
    _require(MIN_IDEAS <= len(raw) <= MAX_IDEAS, where, f"needs {MIN_IDEAS} to {MAX_IDEAS} ideas")
    _require(bool(meta.get("opener")), where, "a topic with ideas needs an `opener` question")
    ideas = []
    for index, item in enumerate(raw, start=1):
        for key in ("id", "title", "idea"):
            _require(isinstance(item, dict) and bool(item.get(key)), where, f"idea {index} needs `{key}`")
        _require(bool(_SLUG.fullmatch(str(item["id"]))), where, f"idea {index}: `id` must be lowercase words joined by hyphens")
        ideas.append({key: " ".join(str(item[key]).split()) for key in ("id", "title", "idea")})
    _require(len({i["id"] for i in ideas}) == len(ideas), where, "idea ids must be different from each other")
    return ideas


def _load_topic(path: Path, module_id: str) -> dict:
    text = path.read_text(encoding="utf-8")
    _require(text.startswith("---\n"), path, "missing YAML frontmatter")
    _, front, body = text.split("---\n", 2)
    slug = _slug(path.stem)
    return build_topic(_read_yaml(front) or {}, body.strip(), slug, module_id, path)


def build_topic(meta: dict, explanation: str, slug: str, module_id: str, path: Path | str) -> dict:
    """A validated topic from its frontmatter and explanation. `path` names it in error messages."""
    topic_id = f"{module_id}.{slug}"

    for key in ("title", "summary"):
        _require(bool(meta.get(key)), path, f"missing `{key}`")
    level = meta.get("level", "beginner")
    _require(level in LEVELS, path, f"level must be one of {LEVELS}")

    pinned = meta.get("sheets") or []
    for name in pinned:
        _require(name in sheets.BY_NAME, path, f"unknown cheat sheet {name}")

    resources = []
    for res in meta.get("resources") or []:
        _require(bool(res.get("title")) and bool(res.get("url")), path, "resource needs title and url")
        # A restored archive can carry a lesson, so a link is not trusted to be harmless.
        _require(bool(_URL.match(str(res["url"]))), path, "resource url must be http(s) or a path in the app")
        kind = res.get("type", "doc")
        _require(kind in RESOURCE_TYPES, path, f"resource type must be one of {RESOURCE_TYPES}")
        resources.append(
            {
                "title": res["title"],
                "url": sheets.rewrite_url(res["url"]) or res["url"],
                "type": kind,
                "source": res.get("source", ""),
            }
        )
    seen = {res["url"] for res in resources}
    for name in pinned:
        url = sheets.local_url(name)
        if url not in seen:
            resources.append(
                {"title": sheets.BY_NAME[name]["title"], "url": url, "type": "doc", "source": "OWASP (shipped in this repo)"}
            )

    checks = [{"q": str(c["q"]).strip(), "a": str(c["a"]).strip()} for c in meta.get("checks") or []]
    _require(len(checks) >= MIN_CHECKS, path, f"needs at least {MIN_CHECKS} checks")

    boss_raw = meta.get("boss") or {}
    ideas = _ideas(meta, path)
    questions = _questions(boss_raw.get("questions"), path, topic_id, topic_id, ideas)
    _require(len(questions) >= MIN_BOSS_QUESTIONS, path, f"needs at least {MIN_BOSS_QUESTIONS} questions")

    return {
        "id": topic_id,
        "slug": slug,
        "module_id": module_id,
        "title": meta["title"],
        "level": level,
        # None until the track resolves it: a topic that says nothing needs the one before it.
        "needs": meta.get("needs"),
        # Authors wrap summaries for readability; the page reflows them.
        "summary": " ".join(str(meta["summary"]).split()),
        "explanation": explanation,
        "opener": " ".join(str(meta.get("opener") or "").split()),
        "ideas": ideas,
        "draft": bool(meta.get("draft", False)) or not explanation,
        "resources": resources,
        "checks": checks,
        "sheets": pinned,
        "questions": questions,
    }


def _load_module(path: Path, track_id: str) -> dict:
    meta_path = path / "module.yaml"
    _require(meta_path.is_file(), path, "missing module.yaml")
    meta = _read_yaml(meta_path.read_text(encoding="utf-8")) or {}
    module_id = f"{track_id}.{_slug(path.name)}"
    for key in ("title", "summary"):
        _require(bool(meta.get(key)), meta_path, f"missing `{key}`")
    level = meta.get("level", "beginner")
    _require(level in LEVELS, meta_path, f"level must be one of {LEVELS}")

    topics = [_load_topic(p, module_id) for p in sorted(path.glob("*.md"))]
    _require(bool(topics), path, "module has no topics")

    boss_raw = meta.get("boss") or {}
    questions = _questions(boss_raw.get("questions"), meta_path, module_id)
    _require(len(questions) >= MIN_MODULE_QUESTIONS, meta_path, f"needs at least {MIN_MODULE_QUESTIONS} questions")
    topic_ids = {t["id"] for t in topics}
    for question in questions:
        if question["topic_id"]:
            question["topic_id"] = f"{module_id}.{question['topic_id']}"
            _require(question["topic_id"] in topic_ids, meta_path, f"unknown topic {question['topic_id']}")

    return {
        "id": module_id,
        "slug": _slug(path.name),
        "track_id": track_id,
        "title": meta["title"],
        "level": level,
        "summary": str(meta["summary"]).strip(),
        "topics": topics,
        "questions": questions,
    }


def _link_topics(track: dict, where: Path) -> None:
    """Turn each topic's `needs` into topic ids. They must come earlier in the track, which rules out cycles."""
    seen: list[str] = []
    for topic in (t for m in track["modules"] for t in m["topics"]):
        if topic["needs"] is None:
            topic["needs"] = seen[-1:]
        else:
            topic["needs"] = [f"{track['id']}.{name}" for name in topic["needs"]]
            for need in topic["needs"]:
                _require(need in seen, where, f"{topic['id']} needs {need}, which is not an earlier topic of this track")
        seen.append(topic["id"])


def _load_track(path: Path) -> dict:
    meta_path = path / "track.yaml"
    meta = _read_yaml(meta_path.read_text(encoding="utf-8")) or {}
    track_id = path.name
    for key in ("title", "description"):
        _require(bool(meta.get(key)), meta_path, f"missing `{key}`")
    status = meta.get("status", "live")
    _require(status in ("live", "coming_soon"), meta_path, "status must be live or coming_soon")

    track = {
        "id": track_id,
        "title": meta["title"],
        "tagline": meta.get("tagline", ""),
        "description": str(meta["description"]).strip(),
        "status": status,
        "order": int(meta.get("order", 100)),
        "outline": meta.get("outline") or [],
        "modules": [],
        "questions": [],
    }
    if status == "coming_soon":
        return track

    track["modules"] = [_load_module(p, track_id) for p in sorted(path.iterdir()) if p.is_dir()]
    _require(bool(track["modules"]), path, "live track has no modules")
    _link_topics(track, path)
    boss_raw = meta.get("boss") or {}
    track["questions"] = _questions(boss_raw.get("scenarios"), meta_path, track_id)
    _require(len(track["questions"]) >= MIN_TRACK_SCENARIOS, meta_path, f"needs at least {MIN_TRACK_SCENARIOS} scenarios")
    return track


def load(root: Path = CONTENT_DIR) -> list[dict]:
    _require(root.is_dir(), root, "content directory not found")
    tracks = [_load_track(p) for p in sorted(root.iterdir()) if (p / "track.yaml").is_file()]
    return sorted(tracks, key=lambda t: (t["order"], t["id"]))


def load_capstone(path: Path) -> dict:
    """The Capstone: one attack through all the Tracks, asked in order."""
    meta = _read_yaml(path.read_text(encoding="utf-8")) or {}
    for key in ("title", "steps"):
        _require(bool(meta.get(key)), path, f"missing `{key}`")
    questions = _questions(meta["steps"], path, CAPSTONE)
    for question in questions:
        _require(question["topic_id"] in _TOPICS, path, f"unknown topic {question['topic_id']}")
    return {"id": CAPSTONE, "title": meta["title"], "questions": questions}


TRACKS: list[dict] = load()

_TRACKS = {t["id"]: t for t in TRACKS}
_MODULES = {m["id"]: m for t in TRACKS for m in t["modules"]}
_TOPICS = {tp["id"]: tp for m in _MODULES.values() for tp in m["topics"]}

THE_CAPSTONE = load_capstone(CONTENT_DIR.parent / "capstone.yaml")


def find_track(track_id: str) -> dict | None:
    return _TRACKS.get(track_id)


def find_module(module_id: str) -> dict | None:
    return _MODULES.get(module_id)


def find_topic(topic_id: str) -> dict | None:
    """A curriculum topic, or a Workshop lesson that is ready."""
    return _TOPICS.get(topic_id) or _workshop_topic(topic_id)


def _workshop_topic(topic_id: str) -> dict | None:
    module_id, _, slug = topic_id.partition(".")
    row = db.get_lesson(topic_id) if module_id == WORKSHOP else None
    if row is None or row["status"] != "ready":
        return None
    # Built again on every read, so a lesson from an edited archive gets the same checks as a new one.
    try:
        saved = json.loads(row["lesson"])
        meta = {**saved["meta"], "resources": []}  # only shipped sheets, never outside links
        return build_topic(meta, saved["explanation"], slug, WORKSHOP, "Workshop lesson")
    except (*UNUSABLE, ValueError):
        return None


def topic_href(topic: dict) -> str:
    if topic["module_id"] == WORKSHOP:
        return f"/workshop/{topic['slug']}"
    module = _MODULES[topic["module_id"]]
    return f"/track/{module['track_id']}/{module['slug']}/{topic['slug']}"


def all_topics() -> list[dict]:
    return list(_TOPICS.values())


def tree() -> list[dict]:
    """The map: everything needed to draw tracks, modules and topics. No lesson bodies, no rubrics."""
    return [
        {
            **{k: t[k] for k in ("id", "title", "tagline", "description", "status", "outline")},
            "modules": [
                {
                    **{k: m[k] for k in ("id", "slug", "title", "level", "summary")},
                    "topics": [
                        {k: tp[k] for k in ("id", "slug", "title", "level", "summary", "draft", "needs")}
                        for tp in m["topics"]
                    ],
                }
                for m in t["modules"]
            ],
        }
        for t in TRACKS
    ]


def topic_page(topic: dict) -> dict:
    """A topic as the learner reads it. Rubrics stay on the server until a test reveals them."""
    page = {
        **{k: topic[k] for k in ("id", "slug", "title", "level", "summary", "explanation", "draft", "resources", "checks")},
        # The title says what an idea is about. The idea itself would give the answer away.
        "ideas": [{k: idea[k] for k in ("id", "title")} for idea in topic["ideas"]],
        "href": topic_href(topic),
        "written_by": None,
    }
    if topic["module_id"] == WORKSHOP:
        row = db.get_lesson(topic["id"])
        place = {"id": WORKSHOP, "title": "Workshop"}
        return {
            **page,
            "written_by": {"model": row["model"], "at": row["created_at"], "request": row["request"]},
            "module": {**place, "slug": WORKSHOP},
            "track": place,
            "prev": None,
            "next": None,
        }
    module = _MODULES[topic["module_id"]]
    track = _TRACKS[module["track_id"]]
    siblings = module["topics"]
    index = siblings.index(topic)
    return {
        **page,
        "module": {"id": module["id"], "slug": module["slug"], "title": module["title"]},
        "track": {"id": track["id"], "title": track["title"]},
        "prev": siblings[index - 1]["slug"] if index > 0 else None,
        "next": siblings[index + 1]["slug"] if index + 1 < len(siblings) else None,
    }
