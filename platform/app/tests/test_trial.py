import json

import ai
import db
import pytest
import trial
from ai.providers import MockProvider


class Model(MockProvider):
    """Answers every sample the way the sample file asks for, unless told to fail."""

    def __init__(self, error=None):
        super().__init__()
        self.samples = trial.load_samples()
        self.error = error

    async def chat(self, system, messages, schema=None, timeout=None):
        payload = json.loads(messages[-1]["content"])
        self.calls.append(payload)
        if self.error:
            raise self.error
        if "message" in payload:
            sample = next(s for s in self.samples["spar"] if s["says"] == payload["message"])
            verdict = sample.get("verdict", ["none"])[0]
            wrong = "This part." if verdict in ("wrong", "partly") else ""
            return json.dumps({"kind": sample.get("kind", "answer"), "verdict": verdict, "right": "", "wrong": wrong, "fact": "A fact.", "question": "And then?", "beyond_page": False, "ideas": []})
        sample = next(s for s in self.samples["boss"] if s["says"] == payload["exchange"][-1]["text"])
        # The first k points in full, for a k whose score is in the fair range.
        size, claims = len(payload["rubric"]), sample["wrong_claims"][0]
        low, high = sample["score"]
        full = next(k for k in range(size + 1) if low <= max(0, k * 100 / size - 10 * claims) <= high)
        points = [{"point": i, "shown": "full" if i < full else "none"} for i in range(size)]
        return json.dumps({"points": points, "wrong_claims": ["No."] * claims, "feedback": "Fine.", "followup": ""})


async def test_a_good_model_passes_every_sample():
    results = await trial.run(Model())
    assert [r["problems"] for r in results] == [[]] * 14


async def test_a_poor_model_is_shown_up():
    results = await trial.run(MockProvider())
    problems = " ".join(p for r in results for p in r["problems"])
    assert "expected wrong" in problems and "gave credit for" in problems and "scored" in problems


async def test_a_bad_key_stops_the_trial_early_and_a_declined_message_does_not():
    failing = Model(ai.AIError("The key was refused."))
    assert len(await trial.run(failing)) == trial.GIVE_UP_AFTER == len(failing.calls)
    assert len(await trial.run(Model(ai.AIDeclined()))) == 14


async def test_the_cost_is_known_for_the_default_models_only():
    for provider in ("anthropic", "openai", "google", "openrouter"):
        guess = await trial.estimate({"provider": provider, "model": ai.PRESETS[provider]["model"]})
        assert guess["requests"] == 14 and 0.1 < guess["cost"] < 5
    unknown = {"provider": "openai", "model": "something-else"}
    assert "do not know" in trial.cost_text(unknown, await trial.estimate(unknown))


@pytest.mark.parametrize("answer", ["", "no", "y"])
async def test_nothing_is_sent_without_a_yes(monkeypatch, capsys, answer):
    monkeypatch.setattr("builtins.input", lambda _: answer)
    monkeypatch.setattr(ai, "build_provider", lambda _: pytest.fail("built a provider"))
    assert await trial.main([]) == 1
    out = capsys.readouterr().out
    assert "14 requests" in out and "$" in out and "Nothing was sent." in out


async def test_the_replies_are_written_down_and_progress_is_untouched(monkeypatch, capsys):
    model = Model()
    monkeypatch.setattr(ai, "build_provider", lambda _: model)
    before = list(db._conn().iterdump())
    assert await trial.main(["--yes"]) == 0
    [path] = (db.DATA_DIR / "trials").iterdir()
    text = path.read_text()
    assert "14 of 14 samples" in text and "And then?" in text and path.name in capsys.readouterr().out
    assert list(db._conn().iterdump()) == before
