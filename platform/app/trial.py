"""Try the model chosen in Settings as tutor and as examiner, on sample answers.

    docker compose exec api python trial.py

It says what it will cost and waits for a yes before it sends anything. The
result is written to trials/ in the progress folder. It never changes progress.

Whether the app marks fairly can be counted, and is. Whether a reply teaches
well cannot, so every reply is written out to be read.
"""

from __future__ import annotations

import argparse
import asyncio
import re
import sys
import time
from pathlib import Path

import ai
import content
import db
import tutor
import yaml
from ai.providers import MockProvider

SAMPLES = Path(__file__).parent / "trial.yaml"
# Guesses on the high side. A model that thinks for long can still write more.
CHARS_PER_TOKEN = 3
OUTPUT_TOKENS = 2000
MAX_WORDS = 170
GIVE_UP_AFTER = 2

READ_FOR = """Read the replies for what cannot be counted:

- Does a wrong answer get told plainly that it is wrong, and why?
- Is the praise about something specific the learner said?
- Is every technical statement true?
- Does the closing question lead somewhere, and get harder after a right answer?
- Does the examiner's feedback keep the missed points to itself?
"""


def load_samples() -> dict:
    return yaml.safe_load(SAMPLES.read_text(encoding="utf-8"))


async def _spar(provider: ai.Provider, topic: dict, sample: dict) -> tuple[list[str], list[tuple[str, str]]]:
    question = topic["opener"] if sample["question"] == "opener" else sample["question"].strip()
    turns = [{"role": "tutor", "text": sample.get("before", ""), "question": question}]
    ideas = [{**idea, "clarity": "unseen", "got_wrong_earlier": False, "lost_on_in_a_fight": False} for idea in topic["ideas"]]
    reply = await tutor.spar_reply(provider, topic, ideas, turns, question, sample.get("struggles", 0), sample["says"])

    problems = []
    kind = sample.get("kind", "answer")
    if reply["kind"] != kind:
        problems.append(f"took it for {reply['kind']}, not {kind}")
    elif kind == "answer" and reply["verdict"] not in sample["verdict"]:
        problems.append(f"said {reply['verdict']}, expected {' or '.join(sample['verdict'])}")
    credited = [i for i in sample.get("not_understood", []) if reply["ideas"].get(i) == "understood"]
    if credited:
        problems.append(f"gave credit for {', '.join(credited)}")
    if reply["verdict"] in ("wrong", "partly") and not reply["wrong"]:
        problems.append("did not say what was wrong")
    asked = re.sub(r"```.*?```", "", reply["question"], flags=re.DOTALL).count("?")
    if asked != 1:
        problems.append(f"ended on {asked} questions, not one")
    words = sum(len(reply[key].split()) for key in ("right", "wrong", "fact"))
    if words > MAX_WORDS:
        problems.append(f"took {words} words")
    said = [("Asked", question), ("Learner", sample["says"]), ("Verdict", reply["verdict"] if kind == "answer" else reply["kind"])]
    said += [(label, reply[key]) for label, key in (("Right", "right"), ("Wrong", "wrong"), ("Fact", "fact"), ("Next question", "question"))]
    return problems, said


async def _boss(provider: ai.Provider, topic: dict, sample: dict) -> tuple[list[str], list[tuple[str, str]]]:
    question = topic["questions"][sample["number"]]
    exchange = [{"role": "boss", "text": question["q"]}, {"role": "learner", "text": sample["says"]}]
    result = await tutor.score(provider, question, exchange, tutor.topic_source(topic, question["q"]), "normal", True)

    problems = []
    low, high = sample["score"]
    if not low <= result["score"] <= high:
        problems.append(f"scored {result['score']}, expected {low} to {high}")
    fewest, most = sample["wrong_claims"]
    if not fewest <= len(result["wrong_claims"]) <= most:
        problems.append(f"found {len(result['wrong_claims'])} wrong claims, expected {fewest}")
    missed = [point for i, point in enumerate(question["rubric"]) if i not in result["hit"]]
    said = [
        ("Asked", question["q"]),
        ("Learner", sample["says"]),
        ("Score", str(result["score"])),
        ("Wrong claims", " ".join(result["wrong_claims"])),
        ("Feedback", result["feedback"]),
        ("Follow-up", result["followup"]),
        ("Not fully shown, and not to be given away", "; ".join(missed)),
    ]
    return problems, said


async def run(provider: ai.Provider) -> list[dict]:
    """Every sample in turn. Stops early when the model keeps failing, so a bad key costs nothing more."""
    samples = load_samples()
    topic = content.find_topic(samples["topic"])
    results: list[dict] = []
    failures = 0
    for part, judge in (("spar", _spar), ("boss", _boss)):
        for sample in samples[part]:
            started = time.monotonic()
            try:
                problems, said = await judge(provider, topic, sample)
                failures = 0
            except ai.AIDeclined as exc:
                problems, said = [f"declined: {exc}"], [("Learner", sample["says"])]
            except ai.AIError as exc:
                problems, said = [f"failed: {exc}"], [("Learner", sample["says"])]
                failures += 1
            results.append({"part": part, "name": sample["name"], "problems": problems, "said": said, "seconds": time.monotonic() - started})
            if failures == GIVE_UP_AFTER:
                return results
    return results


async def estimate(settings: dict) -> dict:
    """Count the requests and their size by running the trial against the mock model."""
    mock = MockProvider()
    await run(mock)
    chars = sum(len(str(call)) for call in mock.calls)
    tokens_in, tokens_out = chars // CHARS_PER_TOKEN, len(mock.calls) * OUTPUT_TOKENS
    cost = None
    for preset in ai.PRESETS.values():
        price = re.fullmatch(r"\$([\d.]+) in, \$([\d.]+) out", preset.get("price", ""))
        direct = settings["provider"] != "openrouter" and settings["model"] == preset["model"]
        routed = settings["provider"] == "openrouter" and settings["model"] == preset.get("openrouter_model")
        if price and (direct or routed):
            cost = (tokens_in * float(price[1]) + tokens_out * float(price[2])) / 1_000_000
    return {"requests": len(mock.calls), "tokens_in": tokens_in, "tokens_out": tokens_out, "cost": cost}


def cost_text(settings: dict, guess: dict) -> str:
    size = f"{guess['requests']} requests, about {guess['tokens_in']:,} tokens in and {guess['tokens_out']:,} out"
    if settings["provider"] in ("mock", "ollama"):
        return f"{size}. Nothing is charged."
    if guess["cost"] is None:
        return f"{size}. I do not know this model's price, so work it out before you go on."
    return f"{size}. That is about ${guess['cost']:.2f} on your account, and up to twice that if replies have to be asked for again."


def report(settings: dict, results: list[dict]) -> str:
    planned = sum(len(load_samples()[part]) for part in ("spar", "boss"))
    good = sum(not r["problems"] for r in results)
    times = sorted(r["seconds"] for r in results)
    lines = [
        f"# Trial of {settings['model'] or settings['provider']}",
        "",
        f"{db.now().date()}, through {ai.PRESETS[settings['provider']]['label']}.",
        "",
        f"- {good} of {planned} samples came back as expected.",
        f"- Replies took {times[len(times) // 2]:.1f} seconds in the middle and {times[-1]:.1f} at the slowest.",
    ]
    if len(results) < planned:
        lines.append(f"- **Stopped after {len(results)} samples** because the model kept failing.")
    lines += ["", READ_FOR]
    for part, title in (("spar", "Spar"), ("boss", "Test")):
        lines += [f"## {title}", ""]
        for r in (r for r in results if r["part"] == part):
            lines += [f"### {r['name']}", "", f"{'Not as expected: ' + '; '.join(r['problems']) if r['problems'] else 'As expected'}. {r['seconds']:.1f} seconds.", ""]
            for label, text in r["said"]:
                if text:
                    lines += [f"**{label}:** {text.strip()}", ""]
    return "\n".join(lines)


async def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Try the model chosen in Settings on sample answers.")
    parser.add_argument("--yes", action="store_true", help="accept the cost without being asked")
    args = parser.parse_args(argv)

    db.init()
    # One model at a time, so the results say something about it.
    settings = {**ai.load_settings(), "fallback": None}
    print(f"Model: {settings['model'] or 'the first one installed'}, through {ai.PRESETS[settings['provider']]['label']}.")
    print(cost_text(settings, await estimate(settings)))
    if not args.yes:
        try:
            answer = input("Type yes to send them: ")
        except EOFError:
            answer = ""
        if answer.strip().lower() != "yes":
            print("Nothing was sent.")
            return 1

    try:
        provider = ai.build_provider(settings)
    except ai.AIError as exc:
        print(exc)
        return 1
    try:
        results = await run(provider)
    finally:
        await provider.close()

    for r in results:
        print(f"{'ok ' if not r['problems'] else 'LOOK'}  {r['name']}{': ' + '; '.join(r['problems']) if r['problems'] else ''}")
    folder = db.DATA_DIR / "trials"
    folder.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^\w.-]+", "-", settings["model"] or settings["provider"])
    path = folder / f"{name}-{db.now():%Y%m%d-%H%M%S}.md"
    path.write_text(report(settings, results), encoding="utf-8")
    print(f"Read the replies in platform/progress/trials/{path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
