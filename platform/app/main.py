import asyncio
import html
import io
import time
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel, Field

import ai
import ask
import backup
import boss
import content
import db
import drill
import game
import keystore
import names
import player
import practice_range
import spar
import tutor
import path
import quickcheck
import workshop
from sheets import SHEETS_DIR

STATUS_TTL = 30.0
TEST_SECONDS = 30

# One provider per settings value; rebuilt when the settings change.
_provider: ai.Provider | None = None
_provider_for: dict | None = None
_status: tuple[float, dict] | None = None
# Lessons being written. Held here so the tasks are not garbage collected.
_writing: set[asyncio.Task] = set()


async def _drop_provider() -> None:
    global _provider, _provider_for, _status
    if _provider is not None:
        await _provider.close()
    _provider = _provider_for = _status = None
    ai.fallback.forget()


async def get_provider() -> ai.Provider:
    """The configured provider. Raises AIError when the settings cannot work."""
    global _provider, _provider_for
    settings = ai.load_settings()
    if ai.sign_in_expired(settings):
        raise ai.AISignInExpired()
    if _provider is None or _provider_for != settings:
        await _drop_provider()
        _provider = ai.build_provider(settings)
        _provider_for = settings
    return _provider


async def ai_status() -> dict:
    """Whether a model is reachable right now. Cached briefly so page loads stay fast."""
    global _status
    if _status and time.monotonic() - _status[0] < STATUS_TTL:
        return _status[1]
    settings = ai.load_settings()
    result = {"available": False, "provider": settings["provider"], "model": settings["model"], "detail": ""}
    try:
        provider = await get_provider()
        if settings["kind"] != "mock":
            # Listing models is free, and fails when the key or the address is wrong.
            models = await provider.list_models()
            if not settings["model"]:
                if not models:
                    raise ai.AIError("The model server is running but has no models. Pull one first.")
                result["model"] = models[0]
        result["available"] = True
        if isinstance(provider, ai.FallbackProvider) and provider.resting():
            result.update(model=settings["fallback"]["model"], provider=settings["fallback"]["provider"], detail=_standing_in(settings))
    except ai.AIError as exc:
        result["detail"] = str(exc)
        if settings["fallback"] and await _fallback_ready(settings["fallback"]):
            result.update(available=True, model=settings["fallback"]["model"], provider=settings["fallback"]["provider"], detail=f"{exc} {_standing_in(settings)}")
    _status = (time.monotonic(), result)
    return result


def _standing_in(settings: dict) -> str:
    return f"{settings['model'] or settings['provider']} is not answering, so {settings['fallback']['model'] or settings['fallback']['provider']} is standing in."


async def _fallback_ready(settings: dict) -> bool:
    try:
        provider = ai.build_provider(settings)
    except ai.AIError:
        return False
    try:
        return bool(await provider.list_models())
    except ai.AIError:
        return False
    finally:
        await provider.close()


async def ready_provider() -> ai.Provider | None:
    return await get_provider() if (await ai_status())["available"] else None


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.fail_unfinished_lessons()
    yield
    for task in list(_writing):
        task.cancel()
    await _drop_provider()


app = FastAPI(title="Tetra", lifespan=lifespan)

db.init()
keystore.move_out_of_database()


@app.get("/sources/owasp/{filename}", response_class=HTMLResponse)
def owasp_sheet(filename: str):
    path = (SHEETS_DIR / filename).resolve()
    if path.suffix != ".md" or not path.is_relative_to(SHEETS_DIR.resolve()) or not path.is_file():
        raise HTTPException(status_code=404, detail="Sheet not found")
    body = html.escape(path.read_text(encoding="utf-8"))
    title = html.escape(filename)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{title}</title>
<style>
  body {{ font: 15px/1.5 ui-sans-serif, system-ui, sans-serif; max-width: 48rem; margin: 2rem auto; padding: 0 1rem; background: #0f1419; color: #e7ecf1; }}
  p {{ color: #9fb0c3; }}
  a {{ color: #34d399; }}
  pre {{ white-space: pre-wrap; }}
</style></head>
<body>
<p><a href="https://github.com/OWASP/CheatSheetSeries">OWASP Cheat Sheet Series</a>, by the OWASP Foundation and contributors ·
<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a> · unmodified copy</p>
<pre>{body}</pre>
</body></html>"""


# ── Curriculum ────────────────────────────────────────────────────────────────

@app.get("/api/curriculum")
def get_curriculum():
    return content.tree()


@app.get("/api/topic/{topic_id}")
def get_topic(topic_id: str):
    topic = content.find_topic(topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Topic not found")
    db.mark_visited(topic_id)
    return content.topic_page(topic)


# ── Player ────────────────────────────────────────────────────────────────────

@app.get("/api/player")
def get_player():
    return player.summary()


class GameSettings(BaseModel):
    difficulty: str
    interview: bool = False


@app.put("/api/settings/game")
def put_game_settings(body: GameSettings):
    try:
        player.save_game(body.difficulty, body.interview)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"difficulty": player.difficulty(), "interview": player.interview_mode(), "rules": game.DIFFICULTIES}


@app.post("/api/setup/finish")
def finish_setup():
    player.finish_setup()
    return {"setup_done": True}


class Names(BaseModel):
    character: str = ""
    tutor: str = ""


@app.put("/api/settings/names")
def put_names(body: Names):
    try:
        names.save(body.character, body.tutor)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return names.get()


# ── AI ────────────────────────────────────────────────────────────────────────

@app.get("/api/ai/status")
async def get_ai_status():
    return await ai_status()


@app.get("/api/ai/settings")
def get_ai_settings():
    return ai.public_settings()


class AiSettings(BaseModel):
    provider: str
    model: str = ""
    base_url: str = ""
    # Omitted or null keeps the stored key; an empty string clears it.
    api_key: str | None = None


@app.put("/api/ai/settings")
async def put_ai_settings(body: AiSettings):
    try:
        ai.save_settings(body.provider, body.model, body.base_url, body.api_key)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    await _drop_provider()
    return ai.public_settings()


class Fallback(BaseModel):
    # Empty turns the fallback off.
    provider: str = ""
    model: str = ""
    base_url: str = ""
    api_key: str | None = None


@app.put("/api/ai/fallback")
async def put_ai_fallback(body: Fallback):
    try:
        ai.save_fallback(body.provider, body.model, body.base_url, body.api_key)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    await _drop_provider()
    return ai.public_settings()


@app.post("/api/ai/fallback/test")
async def test_fallback():
    settings = ai.load_settings()["fallback"]
    if not settings:
        return {"ok": False, "model": "", "detail": "No fallback model is set."}
    return await _try(settings)


class SignIn(BaseModel):
    origin: str
    model: str = ""


@app.post("/api/ai/openrouter/begin")
def begin_openrouter(body: SignIn):
    try:
        return {"url": ai.openrouter.begin(body.origin, body.model)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


class SignInCode(BaseModel):
    code: str


@app.post("/api/ai/openrouter/finish")
async def finish_openrouter(body: SignInCode):
    try:
        await ai.openrouter.finish(body.code)
    except ai.AIError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    await _drop_provider()
    return ai.public_settings()


@app.get("/api/ai/models")
async def get_ai_models():
    try:
        return {"models": await (await get_provider()).list_models(), "detail": ""}
    except ai.AIError as exc:
        return {"models": [], "detail": str(exc)}


@app.post("/api/ai/test")
async def test_ai():
    """Send one real request to the configured model, and never to its fallback."""
    global _status
    _status = None
    settings = {**ai.load_settings(), "fallback": None}
    if ai.sign_in_expired(settings):
        return {"ok": False, "model": "", "detail": str(ai.AISignInExpired())}
    result = await _try(settings)
    if result["ok"]:
        ai.fallback.forget()  # it is back
    return result


async def _try(settings: dict) -> dict:
    try:
        provider = ai.build_provider(settings)
    except ai.AIError as exc:
        return {"ok": False, "model": "", "detail": str(exc)}
    try:
        question = [{"role": "user", "content": "Say ready."}]
        reply = await asyncio.wait_for(provider.chat("You are a connection test. Reply with the single word: ready", question), TEST_SECONDS)
        return {"ok": True, "model": provider.model, "detail": reply.strip()[:80]}
    except asyncio.TimeoutError:
        return {"ok": False, "model": "", "detail": f"No answer in {TEST_SECONDS} seconds. The model may be overloaded. Try again later, or choose another."}
    except ai.AIError as exc:
        return {"ok": False, "model": "", "detail": str(exc)}
    finally:
        await provider.close()


class ExplainRequest(BaseModel):
    topic_id: str
    question: str
    history: list[dict] = []


@app.post("/api/ai/explain")
async def ai_explain(req: ExplainRequest):
    topic = content.find_topic(req.topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Topic not found")
    provider = await ready_provider()
    if provider is None:
        raise HTTPException(status_code=503, detail=(await ai_status())["detail"] or "No AI model is connected.")

    async def body():
        try:
            async for text in tutor.explain_stream(provider, topic, req.question, req.history):
                yield text
        except ai.AIError as exc:
            yield f"\n\n[{names.get()['tutor']} had to stop: {exc}]"

    return StreamingResponse(body(), media_type="text/plain; charset=utf-8")


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=ask.MAX_QUESTION)
    history: list[dict] = Field(default=[], max_length=100)


@app.post("/api/ai/ask")
async def ai_ask(req: AskRequest):
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Write a question first.")
    provider = await ready_provider()
    if provider is None:
        raise HTTPException(status_code=503, detail=(await ai_status())["detail"] or "No AI model is connected.")

    reply = ask.stream(provider, req.question, req.history)
    # The first piece is awaited here, so a refused key or an unreachable model is an error and not a reply.
    try:
        first = await anext(reply, "")
    except ai.AIError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    async def body():
        yield first
        try:
            async for text in reply:
                yield text
        except ai.AIError as exc:
            yield f"\n\n[{names.get()['tutor']} had to stop: {exc}]"

    return StreamingResponse(body(), media_type="text/plain; charset=utf-8")


# ── Spars ─────────────────────────────────────────────────────────────────────

@app.get("/api/spar/{topic_id}")
def get_spar(topic_id: str):
    try:
        return spar.view(topic_id)
    except spar.SparError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc))


class SparMessage(BaseModel):
    text: str
    seen_turns: int


@app.post("/api/spar/{topic_id}")
async def reply_spar(topic_id: str, body: SparMessage, tasks: BackgroundTasks):
    try:
        if ai.sign_in_expired(ai.load_settings()):
            raise spar.SparError(str(ai.AISignInExpired()), 409)
        result = await spar.reply(topic_id, body.text, body.seen_turns, await ready_provider())
    except spar.SparError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc))
    if result["turns"][-1]["cleared"]:
        tasks.add_task(backup.run)
    return result


# ── Drills ────────────────────────────────────────────────────────────────────

class CardAnswer(BaseModel):
    text: str = ""
    # The steps of an order card, as the learner arranged them.
    steps: list[str] = Field(default=[], max_length=20)


@app.get("/api/drill/{topic_id}")
def get_drill(topic_id: str):
    try:
        return drill.deal(topic_id)
    except drill.DrillError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc))


@app.post("/api/drill/{topic_id}/finish")
def finish_drill(topic_id: str, tasks: BackgroundTasks):
    try:
        result = drill.finish(topic_id)
    except drill.DrillError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc))
    if result["xp_awarded"]:
        tasks.add_task(backup.run)
    return result


@app.post("/api/drill/{topic_id}/{kind}/{n}")
async def mark_card(topic_id: str, kind: str, n: int, body: CardAnswer):
    # Only an explain card is read by the model, so the others never wait for it.
    provider = await ready_provider() if kind == "explain" and body.text.strip() else None
    try:
        return await drill.mark(topic_id, kind, n, body.text, body.steps, provider)
    except drill.DrillError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc))


# ── Workshop ──────────────────────────────────────────────────────────────────

@app.get("/api/quiz/{topic_id}")
def get_quiz(topic_id: str):
    return quickcheck.view(topic_id)


class QuizAnswers(BaseModel):
    answers: list[str]


class QuizAnswer(BaseModel):
    answer: str


@app.post("/api/quiz/{topic_id}/{index}")
def mark_answer(topic_id: str, index: int, body: QuizAnswer):
    if not 0 <= index < len(quickcheck.QUIZZES.get(topic_id, [])):
        raise HTTPException(status_code=404, detail="No such question.")
    return quickcheck.mark(topic_id, index, body.answer)


@app.post("/api/quiz/{topic_id}")
def grade_quiz(topic_id: str, body: QuizAnswers):
    if topic_id not in quickcheck.QUIZZES:
        raise HTTPException(status_code=404, detail="This topic has no quick check.")
    result = quickcheck.grade(topic_id, body.answers)
    return {**result, "can_test": not path.why_closed("topic", topic_id, db.cleared())}


@app.get("/api/workshop")
def get_workshop():
    return {"lessons": workshop.listing()}


class LessonRequest(BaseModel):
    request: str


async def _write_lesson(lesson_id: str) -> None:
    # Its own provider: the shared one is closed whenever the settings change.
    provider = ai.build_provider(ai.load_settings())
    try:
        if await workshop.write(lesson_id, provider):
            await backup.run()
    finally:
        await provider.close()


@app.post("/api/workshop")
async def request_lesson(body: LessonRequest):
    try:
        provider = await ready_provider()
        if provider is None:
            raise HTTPException(status_code=503, detail=(await ai_status())["detail"] or "The Workshop needs an AI model.")
        lesson_id = await workshop.request_lesson(provider, body.request)
    except workshop.Declined as exc:
        return {"accepted": False, "reason": str(exc), "suggestion": exc.suggestion, "id": ""}
    except workshop.Busy as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except ai.AIDeclined as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except ai.AIError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    task = asyncio.create_task(_write_lesson(lesson_id))
    _writing.add(task)
    task.add_done_callback(_writing.discard)
    return {"accepted": True, "reason": "", "suggestion": "", "id": lesson_id}


@app.delete("/api/workshop/{lesson_id}")
def delete_lesson(lesson_id: str):
    if not db.delete_lesson(lesson_id):
        raise HTTPException(status_code=404, detail="Lesson not found")
    return {"ok": True}


# ── The Range ─────────────────────────────────────────────────────────────────

class RangeLimits(BaseModel):
    lookup: str
    message: str
    refund: str

    def checked(self) -> dict:
        limits = self.model_dump(include=set(practice_range.LIMITS))
        if not practice_range.valid(limits):
            raise HTTPException(status_code=400, detail="Unknown limit")
        return limits


class Ticket(RangeLimits):
    ticket: str = Field(min_length=1, max_length=practice_range.MAX_TICKET)


@app.get("/api/range")
def get_range():
    return practice_range.about()


@app.post("/api/range/attack")
async def range_attack(body: Ticket):
    limits = body.checked()
    provider = await ready_provider()
    if provider is None:
        raise HTTPException(status_code=503, detail="The assistant needs an AI model to run on. Connect one in Settings.")
    try:
        return await practice_range.attack(provider, body.ticket, limits)
    except ai.AIError as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@app.post("/api/range/check")
def range_check(body: RangeLimits):
    return practice_range.check(body.checked())


# ── Tests ─────────────────────────────────────────────────────────────────────

def _fight_error(exc: boss.FightError) -> HTTPException:
    return HTTPException(status_code=exc.status, detail=str(exc))


class StartFight(BaseModel):
    tier: str
    target_id: str
    # Omitted means the learner's settings.
    difficulty: str | None = None
    interview: bool | None = None


@app.post("/api/boss/start")
async def start_fight(body: StartFight):
    try:
        fight_id = boss.start(
            body.tier,
            body.target_id,
            body.difficulty or player.difficulty(),
            ai_ready=(await ai_status())["available"],
            interview=player.interview_mode() if body.interview is None else body.interview,
        )
    except boss.FightError as exc:
        raise _fight_error(exc)
    return {"id": fight_id}


@app.get("/api/boss/{fight_id}")
def get_fight(fight_id: str):
    fight = db.get_fight(fight_id)
    if fight is None:
        raise HTTPException(status_code=404, detail="Test not found")
    return boss.view(fight)


class Answer(BaseModel):
    text: str = ""
    # The lines chosen in a Spot question.
    marks: list[int] | None = None


@app.post("/api/boss/{fight_id}/answer")
async def answer_fight(fight_id: str, body: Answer, tasks: BackgroundTasks):
    if ai.sign_in_expired(ai.load_settings()) and boss.needs_model(fight_id):
        # The fight waits for a new sign-in instead of switching to self-grading.
        boss.hold(fight_id)
        raise HTTPException(status_code=409, detail=f"{ai.AISignInExpired()} This test will wait for you.")
    try:
        result = await boss.answer(fight_id, body.text, await ready_provider(), body.marks)
    except boss.FightError as exc:
        raise _fight_error(exc)
    if result["phase"] == "done":
        tasks.add_task(backup.run)
    return result


class SelfGrade(BaseModel):
    hit: list[int]


@app.post("/api/boss/{fight_id}/grade")
async def grade_fight(fight_id: str, body: SelfGrade, tasks: BackgroundTasks):
    try:
        result = await boss.self_grade(fight_id, body.hit)
    except boss.FightError as exc:
        raise _fight_error(exc)
    if result["phase"] == "done":
        tasks.add_task(backup.run)
    return result


# ── Progress archive and backup ───────────────────────────────────────────────

@app.get("/api/progress/export")
def export_progress():
    return StreamingResponse(
        io.BytesIO(backup.make_archive()),
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=tetra-progress.zip"},
    )


@app.post("/api/progress/import")
async def import_progress(file: UploadFile = File(...)):
    try:
        backup.restore_archive(await file.read())
    except backup.ArchiveError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    db.fail_unfinished_lessons()
    return {"ok": True}


@app.get("/api/backup/settings")
def get_backup_settings():
    return backup.public_settings()


class S3Settings(BaseModel):
    enabled: bool = False
    endpoint_url: str = ""
    region: str = ""
    bucket: str = ""
    prefix: str = ""
    access_key: str = ""
    # Omitted or null keeps the stored secret.
    secret_key: str | None = None


class BackupSettings(BaseModel):
    local: bool = True
    keep: int = backup.DEFAULT_KEEP
    s3: S3Settings = S3Settings()


@app.put("/api/backup/settings")
def put_backup_settings(body: BackupSettings):
    backup.save_settings(body.local, body.keep, body.s3.model_dump())
    return backup.public_settings()


@app.post("/api/backup/run")
async def run_backup():
    return await backup.run()
