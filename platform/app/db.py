import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))

# Tables that make up Progress. Export and restore cover exactly these; `settings`
# stays on this machine. API keys are not in the database at all: see keystore.py. The first four are v1 tables, kept so
# an old database keeps its records.
PROGRESS_TABLES = (
    "checklist",
    "quiz_answers",
    "practice_sessions",
    "project_notes",
    "fights",
    "xp_events",
    "reviews",
    "topic_visits",
    "profile",
    "spars",
    "lessons",
    "held",
    "active_days",
    "quick_checks",
)

# The reason recorded with the XP a Drill pays.
DRILL = "drill"


def _conn() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DATA_DIR / "progress.db")
    conn.row_factory = sqlite3.Row
    return conn


def init() -> None:
    with _conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS checklist (
                id          TEXT PRIMARY KEY,
                module_id   TEXT NOT NULL,
                item_id     TEXT NOT NULL,
                checked     INTEGER NOT NULL DEFAULT 0,
                checked_at  TEXT
            );
            CREATE TABLE IF NOT EXISTS quiz_answers (
                id          TEXT PRIMARY KEY,
                module_id   TEXT NOT NULL,
                question_id TEXT NOT NULL,
                answer      TEXT,
                answered_at TEXT
            );
            CREATE TABLE IF NOT EXISTS practice_sessions (
                id          TEXT PRIMARY KEY,
                module_id   TEXT NOT NULL,
                prompt_id   TEXT NOT NULL,
                transcript  TEXT,
                score       TEXT,
                feedback    TEXT,
                saved_at    TEXT
            );
            CREATE TABLE IF NOT EXISTS project_notes (
                id          TEXT PRIMARY KEY,
                notes       TEXT,
                updated_at  TEXT
            );
            CREATE TABLE IF NOT EXISTS fights (
                id          TEXT PRIMARY KEY,
                tier        TEXT NOT NULL,
                target_id   TEXT NOT NULL,
                difficulty  TEXT NOT NULL,
                status      TEXT NOT NULL DEFAULT 'active',
                score       INTEGER,
                stars       INTEGER,
                xp_value    INTEGER,
                state       TEXT NOT NULL,
                started_at  TEXT NOT NULL,
                finished_at TEXT
            );
            CREATE INDEX IF NOT EXISTS fights_target ON fights (target_id, tier);
            CREATE TABLE IF NOT EXISTS xp_events (
                id          TEXT PRIMARY KEY,
                amount      INTEGER NOT NULL,
                reason      TEXT NOT NULL,
                ref         TEXT,
                at          TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS reviews (
                topic_id    TEXT PRIMARY KEY,
                stage       INTEGER NOT NULL,
                due_at      TEXT NOT NULL,
                last_at     TEXT
            );
            CREATE TABLE IF NOT EXISTS held (
                topic_id    TEXT PRIMARY KEY,
                held_at     TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS quick_checks (
                topic_id    TEXT PRIMARY KEY,
                passed      INTEGER NOT NULL,
                at          TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS active_days (
                day         TEXT PRIMARY KEY
            );
            CREATE TABLE IF NOT EXISTS topic_visits (
                topic_id    TEXT PRIMARY KEY,
                visited_at  TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS profile (
                id          TEXT PRIMARY KEY CHECK (id = 'me'),
                character   TEXT,
                tutor       TEXT
            );
            CREATE TABLE IF NOT EXISTS spars (
                topic_id    TEXT PRIMARY KEY,
                state       TEXT NOT NULL,
                updated_at  TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS lessons (
                id          TEXT PRIMARY KEY,
                title       TEXT NOT NULL,
                request     TEXT NOT NULL,
                status      TEXT NOT NULL,
                detail      TEXT NOT NULL DEFAULT '',
                model       TEXT NOT NULL DEFAULT '',
                lesson      TEXT,
                created_at  TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS settings (
                key         TEXT PRIMARY KEY,
                value       TEXT NOT NULL
            );
        """)


def now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(moment: datetime | None = None) -> str:
    return (moment or now()).isoformat()


# ── Settings ──────────────────────────────────────────────────────────────────

def get_setting(key: str) -> dict | None:
    with _conn() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return json.loads(row["value"]) if row else None


def set_setting(key: str, value: dict) -> None:
    with _conn() as conn:
        conn.execute("PRAGMA secure_delete = ON")  # overwrite the old value on disk
        conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, json.dumps(value)))


def compact() -> None:
    """Rewrite the file without its free pages, which still hold deleted values."""
    conn = _conn()
    try:
        conn.execute("VACUUM")
    finally:
        conn.close()


# ── Profile ───────────────────────────────────────────────────────────────────

def get_profile() -> dict:
    with _conn() as conn:
        row = conn.execute("SELECT character, tutor FROM profile").fetchone()
    return dict(row) if row else {}


def set_profile(character: str, tutor: str) -> None:
    with _conn() as conn:
        conn.execute("INSERT OR REPLACE INTO profile (id, character, tutor) VALUES ('me', ?, ?)", (character, tutor))


# ── Fights ────────────────────────────────────────────────────────────────────

def create_fight(tier: str, target_id: str, difficulty: str, state: dict) -> str:
    fight_id = str(uuid.uuid4())
    with _conn() as conn:
        conn.execute(
            "INSERT INTO fights (id, tier, target_id, difficulty, state, started_at) VALUES (?,?,?,?,?,?)",
            (fight_id, tier, target_id, difficulty, json.dumps(state), _iso()),
        )
    return fight_id


def get_fight(fight_id: str) -> dict | None:
    with _conn() as conn:
        row = conn.execute("SELECT * FROM fights WHERE id = ?", (fight_id,)).fetchone()
    if row is None:
        return None
    fight = dict(row)
    fight["state"] = json.loads(fight["state"])
    return fight


def save_fight_state(fight_id: str, state: dict) -> None:
    with _conn() as conn:
        conn.execute("UPDATE fights SET state = ? WHERE id = ?", (json.dumps(state), fight_id))


def finish_fight(fight_id: str, state: dict, status: str, score: int, stars: int, xp_value: int) -> None:
    with _conn() as conn:
        conn.execute(
            "UPDATE fights SET state = ?, status = ?, score = ?, stars = ?, xp_value = ?, finished_at = ? WHERE id = ?",
            (json.dumps(state), status, score, stars, xp_value, _iso(), fight_id),
        )


def first_fight(tier: str, target_id: str) -> dict | None:
    with _conn() as conn:
        row = conn.execute(
            "SELECT id FROM fights WHERE tier = ? AND target_id = ? ORDER BY started_at, rowid LIMIT 1", (tier, target_id)
        ).fetchone()
    return get_fight(row["id"]) if row else None


def last_finished(tier: str) -> str | None:
    with _conn() as conn:
        return conn.execute("SELECT MAX(finished_at) AS at FROM fights WHERE tier = ?", (tier,)).fetchone()["at"]


def times_asked() -> dict[str, int]:
    """How often each question has been put to the learner, in any kind of fight."""
    with _conn() as conn:
        rows = conn.execute("SELECT state FROM fights").fetchall()
    counts: dict[str, int] = {}
    for row in rows:
        state = json.loads(row["state"])
        # `idx` is the open question in a running fight and one past the last asked in a finished one.
        asked = state.get("idx", 0) + (state.get("phase") != "done")
        for question in state.get("questions", [])[:asked]:
            counts[question["id"]] = counts.get(question["id"], 0) + 1
    return counts


def best_xp_value(tier: str, target_id: str) -> int:
    with _conn() as conn:
        row = conn.execute(
            "SELECT MAX(xp_value) AS best FROM fights WHERE tier = ? AND target_id = ? AND status != 'active'",
            (tier, target_id),
        ).fetchone()
    return row["best"] or 0


def cleared() -> dict[str, dict]:
    """Best result per target among won fights, keyed `tier:target_id`."""
    with _conn() as conn:
        rows = conn.execute(
            "SELECT tier, target_id, MAX(stars) AS stars, MAX(score) AS score FROM fights "
            "WHERE status = 'won' AND tier != 'review' GROUP BY tier, target_id"
        ).fetchall()
    return {f"{r['tier']}:{r['target_id']}": {"stars": r["stars"], "score": r["score"]} for r in rows}


def recent_fights(limit: int = 10) -> list[dict]:
    with _conn() as conn:
        rows = conn.execute(
            "SELECT id, tier, target_id, difficulty, status, score, stars, xp_value, finished_at FROM fights "
            "WHERE status != 'active' ORDER BY finished_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


# ── Spars ─────────────────────────────────────────────────────────────────────

def get_spar(topic_id: str) -> dict | None:
    with _conn() as conn:
        row = conn.execute("SELECT state FROM spars WHERE topic_id = ?", (topic_id,)).fetchone()
    return json.loads(row["state"]) if row else None


def save_spar(topic_id: str, state: dict) -> None:
    with _conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO spars (topic_id, state, updated_at) VALUES (?,?,?)",
            (topic_id, json.dumps(state), _iso()),
        )


# ── Workshop lessons ──────────────────────────────────────────────────────────

def create_lesson(lesson_id: str, title: str, request: str) -> None:
    with _conn() as conn:
        conn.execute(
            "INSERT INTO lessons (id, title, request, status, created_at) VALUES (?,?,?,'writing',?)",
            (lesson_id, title, request, _iso()),
        )


def finish_lesson(lesson_id: str, status: str, detail: str = "", model: str = "", lesson: dict | None = None) -> None:
    """Does nothing if the lesson was deleted while it was being written."""
    with _conn() as conn:
        conn.execute(
            "UPDATE lessons SET status = ?, detail = ?, model = ?, lesson = ? WHERE id = ?",
            (status, detail, model, json.dumps(lesson) if lesson else None, lesson_id),
        )


def fail_unfinished_lessons() -> None:
    """Nothing is writing them any more: the app restarted, or they came from an archive."""
    with _conn() as conn:
        conn.execute("UPDATE lessons SET status = 'failed', detail = 'Writing was interrupted. Try again.' WHERE status = 'writing'")


def get_lesson(lesson_id: str) -> dict | None:
    with _conn() as conn:
        row = conn.execute("SELECT * FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
    return dict(row) if row else None


def lessons() -> list[dict]:
    with _conn() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM lessons ORDER BY created_at DESC").fetchall()]


def delete_lesson(lesson_id: str) -> bool:
    """Remove a lesson and what hangs on it. Finished fights and the XP they earned stay."""
    with _conn() as conn:
        found = conn.execute("DELETE FROM lessons WHERE id = ?", (lesson_id,)).rowcount > 0
        if found:
            conn.execute("DELETE FROM fights WHERE target_id = ? AND status = 'active'", (lesson_id,))
            for table in ("spars", "reviews", "topic_visits", "held"):
                conn.execute(f"DELETE FROM {table} WHERE topic_id = ?", (lesson_id,))
    return found


# ── XP ────────────────────────────────────────────────────────────────────────

def add_xp(amount: int, reason: str, ref: str) -> None:
    if amount <= 0:
        return
    with _conn() as conn:
        conn.execute(
            "INSERT INTO xp_events (id, amount, reason, ref, at) VALUES (?,?,?,?,?)",
            (str(uuid.uuid4()), amount, reason, ref, _iso()),
        )


def total_xp() -> int:
    with _conn() as conn:
        return conn.execute("SELECT COALESCE(SUM(amount), 0) AS xp FROM xp_events").fetchone()["xp"]


def pay_drill(topic_id: str, amount: int) -> bool:
    """XP for a Drill, unless this topic paid today. One statement, so finishing twice at once pays once."""
    with _conn() as conn:
        paid = conn.execute(
            "INSERT INTO xp_events (id, amount, reason, ref, at) SELECT ?,?,?,?,? "
            "WHERE NOT EXISTS (SELECT 1 FROM xp_events WHERE reason = ? AND ref = ? AND substr(at, 1, 10) = ?)",
            (str(uuid.uuid4()), amount, DRILL, topic_id, _iso(), DRILL, topic_id, now().date().isoformat()),
        )
    return paid.rowcount > 0


def mark_active() -> None:
    """The learner answered something today, in a Spar, a Drill or a fight."""
    with _conn() as conn:
        conn.execute("INSERT OR IGNORE INTO active_days (day) VALUES (?)", (now().date().isoformat(),))


def active_days() -> set:
    """Days with XP count too, because older progress recorded nothing else."""
    with _conn() as conn:
        rows = conn.execute("SELECT day FROM active_days UNION SELECT DISTINCT substr(at, 1, 10) FROM xp_events").fetchall()
    return {datetime.fromisoformat(r["day"]).date() for r in rows}


# ── Reviews and visits ────────────────────────────────────────────────────────

def get_review(topic_id: str) -> dict | None:
    with _conn() as conn:
        row = conn.execute("SELECT * FROM reviews WHERE topic_id = ?", (topic_id,)).fetchone()
    return dict(row) if row else None


def set_review(topic_id: str, stage: int, due_at: datetime) -> None:
    with _conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO reviews (topic_id, stage, due_at, last_at) VALUES (?,?,?,?)",
            (topic_id, stage, _iso(due_at), _iso()),
        )


def due_reviews() -> list[str]:
    with _conn() as conn:
        rows = conn.execute("SELECT topic_id FROM reviews WHERE due_at <= ? ORDER BY due_at", (_iso(),)).fetchall()
    return [r["topic_id"] for r in rows]


def first_win(topic_id: str) -> str | None:
    """When the topic was checked off: the first pass of its test or its module's."""
    with _conn() as conn:
        row = conn.execute(
            "SELECT MIN(finished_at) AS at FROM fights WHERE status = 'won' "
            "AND ((tier = 'topic' AND target_id = ?) OR (tier = 'module' AND target_id = ?))",
            (topic_id, topic_id.rpartition(".")[0]),
        ).fetchone()
    return row["at"]


def held() -> set[str]:
    with _conn() as conn:
        return {r["topic_id"] for r in conn.execute("SELECT topic_id FROM held").fetchall()}


def set_held(topic_id: str) -> None:
    with _conn() as conn:
        conn.execute("INSERT OR IGNORE INTO held (topic_id, held_at) VALUES (?, ?)", (topic_id, _iso()))


def mark_visited(topic_id: str) -> None:
    with _conn() as conn:
        conn.execute("INSERT OR IGNORE INTO topic_visits (topic_id, visited_at) VALUES (?, ?)", (topic_id, _iso()))


def visited() -> list[str]:
    with _conn() as conn:
        return [r["topic_id"] for r in conn.execute("SELECT topic_id FROM topic_visits").fetchall()]


# ── Quick checks ──────────────────────────────────────────────────────────────

def quick_check(topic_id: str) -> bool | None:
    """Whether the last one was passed. None when never taken."""
    with _conn() as conn:
        row = conn.execute("SELECT passed FROM quick_checks WHERE topic_id = ?", (topic_id,)).fetchone()
    return bool(row["passed"]) if row else None


def save_quick_check(topic_id: str, passed: bool) -> None:
    with _conn() as conn:
        conn.execute("INSERT OR REPLACE INTO quick_checks (topic_id, passed, at) VALUES (?,?,?)", (topic_id, int(passed), _iso()))


def known() -> set[str]:
    with _conn() as conn:
        return {r["topic_id"] for r in conn.execute("SELECT topic_id FROM quick_checks WHERE passed = 1").fetchall()}


# ── Export and restore ────────────────────────────────────────────────────────

def dump_progress() -> dict:
    with _conn() as conn:
        return {
            table: [dict(r) for r in conn.execute(f"SELECT * FROM {table}").fetchall()]
            for table in PROGRESS_TABLES
        }


def replace_progress(data: dict) -> None:
    """Restore replaces Progress: every Progress table is emptied, then filled from the archive."""
    with _conn() as conn:
        for table in PROGRESS_TABLES:
            if table == "profile" and not data.get(table):
                continue  # archives made before names existed must not erase them
            columns = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
            conn.execute(f"DELETE FROM {table}")
            for row in data.get(table, []):
                keys = [c for c in columns if c in row]
                conn.execute(
                    f"INSERT INTO {table} ({', '.join(keys)}) VALUES ({', '.join('?' for _ in keys)})",
                    [row[k] for k in keys],
                )
