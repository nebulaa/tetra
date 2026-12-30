import asyncio
import json

import pytest
from fastapi.testclient import TestClient

import ai
import db
import keystore
import main
from ai import fallback
from ai.fallback import FallbackProvider
from ai.providers import AIDeclined, AIError, MockProvider

client = TestClient(main.app)
ASK = ("system", [{"role": "user", "content": "hi"}])


class Model(MockProvider):
    """Says its name, after a wait, or raises."""

    def __init__(self, name, wait=0.0, error=None, breaks=False):
        super().__init__()
        self.model, self.wait, self.error, self.breaks, self.asked = name, wait, error, breaks, 0

    async def chat(self, *args, **kwargs):
        self.asked += 1
        await asyncio.sleep(self.wait)
        if self.error:
            raise self.error
        return self.model

    async def stream(self, *args):
        self.asked += 1
        await asyncio.sleep(self.wait)
        if self.error and not self.breaks:
            raise self.error
        yield self.model
        if self.breaks:
            raise self.error
        yield "!"


@pytest.fixture(autouse=True)
def rested(monkeypatch):
    fallback.forget()
    monkeypatch.setattr(fallback, "PATIENCE", 0.05)


def pair(first):
    return FallbackProvider(first, Model("second"), "first")


async def said(provider):
    return "".join([text async for text in provider.stream(*ASK)])


@pytest.mark.parametrize("first", [Model("first", wait=30), Model("first", error=AIError("down"))])
async def test_the_second_model_answers_when_the_first_hangs_or_fails(first):
    first.asked = 0
    fallback.forget()
    provider = pair(first)
    assert await provider.chat(*ASK) == "second" and provider.model == "second"
    assert await provider.chat(*ASK) == "second" and await said(provider) == "second!"
    assert first.asked == 1, "left alone after it failed"
    fallback.forget()
    assert await said(provider) == "second!" and first.asked == 2


async def test_the_first_model_answers_when_it_can():
    provider = pair(Model("first"))
    assert await provider.chat(*ASK) == "first" and await said(provider) == "first!"
    assert provider.second.asked == 0 and provider.model == "first"


async def test_a_declined_message_is_not_passed_on():
    provider = pair(Model("first", error=AIDeclined()))
    with pytest.raises(AIDeclined):
        await provider.chat(*ASK)
    with pytest.raises(AIDeclined):
        await said(provider)
    assert provider.second.asked == 0


async def test_a_reply_that_breaks_off_is_not_continued_by_another_model():
    with pytest.raises(AIError):
        await said(pair(Model("first", error=AIError("lost"), breaks=True)))


async def test_too_slow_for_a_drill_is_not_too_slow_for_a_test(monkeypatch):
    monkeypatch.setattr(fallback, "PATIENCE", 5)
    provider = pair(Model("first", wait=0.1))
    assert await provider.chat(*ASK, timeout=0.02) == "second"
    assert await provider.chat(*ASK) == "first"


async def test_when_both_fail_it_says_so():
    provider = FallbackProvider(Model("first", error=AIError("No credit.")), Model("second", error=AIError("Bad key.")), "first")
    with pytest.raises(AIError, match="No credit. The fallback model failed too: Bad key."):
        await provider.chat(*ASK)


def save(**changes):
    return client.put("/api/ai/fallback", json={"provider": "deepseek", "model": "", "base_url": "", "api_key": "sk-second", **changes})


def test_the_fallback_is_saved_and_its_key_kept_apart():
    ai.save_settings("google", "g", "", "sk-first")
    body = save().json()
    assert body["fallback"] == {"provider": "deepseek", "model": "deepseek-flash", "base_url": "https://api.deepseek.com/v1", "has_key": True}
    assert "sk-second" not in json.dumps(body) and "sk-second" not in json.dumps(db.get_setting("ai_fallback"))
    assert isinstance(ai.build_provider(ai.load_settings()), FallbackProvider)
    save(api_key=None, model="other")
    assert ai.load_settings()["fallback"]["api_key"] == "sk-second"
    save(api_key=None, provider="custom", base_url="https://elsewhere.example/v1")
    assert ai.load_settings()["fallback"]["api_key"] == "", "a key never follows to another address"
    assert save(provider="").json()["fallback"] is None
    assert keystore.get("ai_fallback") == {} and ai.load_settings()["api_key"] == "sk-first"


def test_another_model_of_the_same_provider_shares_the_key():
    ai.save_settings("google", "big", "", "sk-first")
    save(provider="google", model="small", api_key="")
    assert ai.load_settings()["fallback"]["api_key"] == "sk-first"
    assert save(provider="google", model="big").status_code == 400
    assert save(provider="mock").status_code == 400 and save(provider="custom").status_code == 400


def test_an_expired_sign_in_does_not_stop_the_fallback():
    ai.save_settings("openrouter", "m", "", "sk-first", expires_at="2020-01-01T00:00:00+00:00")
    assert ai.sign_in_expired(ai.load_settings())
    save()
    assert not ai.sign_in_expired(ai.load_settings())


def test_a_main_model_that_is_down_leaves_the_app_available(monkeypatch):
    ai.save_settings("google", "g", "", "sk-first")
    save()

    class Down(Model):
        async def list_models(self):
            raise AIError("Could not reach it.")

    build = ai.build_provider
    models = {"google": lambda: pair(Down("g")), "deepseek": lambda: Model("second")}
    monkeypatch.setattr(main.ai, "build_provider", lambda settings: models[settings["provider"]]())
    monkeypatch.setattr(main, "_status", None)
    monkeypatch.setattr(main, "_provider", None)
    status = client.get("/api/ai/status").json()
    assert status["available"] and status["model"] == "deepseek-flash" and "standing in" in status["detail"]
    monkeypatch.setattr(main.ai, "build_provider", build)
    monkeypatch.setattr(main, "_status", None)
    monkeypatch.setattr(main, "_provider", None)
