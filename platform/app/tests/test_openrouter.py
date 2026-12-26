import base64
import hashlib
import json
from datetime import timedelta
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest

import ai
import db
from ai import openrouter


def _openrouter(status=200, body=None):
    seen = []

    def handler(request):
        seen.append(json.loads(request.content))
        return httpx.Response(status, json=body or {"key": "sk-or-1"})

    return httpx.MockTransport(handler), seen


async def test_signing_in_saves_a_limited_key_that_expires():
    url = openrouter.begin("http://localhost:8080", "openai/gpt-6.3-astra")
    query = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
    assert query["callback_url"] == "http://localhost:8080/connect/openrouter"
    assert (query["limit"], query["expiration"], query["code_challenge_method"]) == ("10", "30-days", "S256")

    transport, seen = _openrouter()
    await openrouter.finish("the-code", transport)
    digest = hashlib.sha256(seen[0]["code_verifier"].encode()).digest()
    assert base64.urlsafe_b64encode(digest).rstrip(b"=").decode() == query["code_challenge"]

    settings = ai.load_settings()
    assert (settings["provider"], settings["model"], settings["api_key"]) == ("openrouter", "openai/gpt-6.3-astra", "sk-or-1")
    assert not ai.sign_in_expired(settings)
    monthly = {**settings, "expires_at": (db.now() - timedelta(seconds=1)).isoformat()}
    assert ai.sign_in_expired(monthly)


async def test_a_code_nobody_asked_for_and_a_reused_one_are_refused():
    transport, seen = _openrouter()
    with pytest.raises(ai.AIError, match="Start again"):
        await openrouter.finish("planted", transport)
    openrouter.begin("http://localhost:8080", "")
    await openrouter.finish("good", transport)
    with pytest.raises(ai.AIError, match="Start again"):
        await openrouter.finish("good", transport)
    assert len(seen) == 1


async def test_a_refused_exchange_keeps_the_current_provider():
    ai.save_settings("deepseek", "", "", "sk-ds")
    openrouter.begin("http://localhost:8080", "")
    with pytest.raises(ai.AIError, match="did not accept"):
        await openrouter.finish("bad", _openrouter(403, {"error": "x"})[0])
    assert ai.load_settings()["provider"] == "deepseek"


@pytest.mark.parametrize("origin", ["https://evil.test", "http://localhost.evil.test", "http://localhost:80@evil.test", "javascript:1"])
def test_openrouter_is_only_told_to_return_to_this_machine(origin):
    with pytest.raises(ValueError):
        openrouter.begin(origin, "")


def test_changing_the_model_keeps_the_expiry_and_pasting_a_key_drops_it():
    ai.save_settings("openrouter", "m", "", "k", expires_at="2027-01-01T00:00:00+00:00")
    ai.save_settings("openrouter", "m2", "", None)
    assert ai.load_settings()["expires_at"]
    ai.save_settings("openrouter", "m2", "", "pasted")
    assert ai.load_settings()["expires_at"] == ""
