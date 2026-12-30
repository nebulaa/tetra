"""Model providers behind one small interface.

`OpenAICompatProvider` speaks the OpenAI chat-completions dialect, which covers
OpenAI, DeepSeek, Ollama, OpenRouter, LM Studio and most self-hosted servers.
`AnthropicProvider` uses the Anthropic SDK. `MockProvider` needs no network.

A provider takes a system prompt and a message list and returns text. When a
JSON schema is passed, the text is a JSON object; `parse_json` reads it.
"""

from __future__ import annotations

import json
import os
import re
from typing import AsyncIterator, Protocol

import anthropic
import httpx

REQUEST_TIMEOUT = 120.0
MODELS_TIMEOUT = 5.0

# Models that accept server-side refusal fallbacks. Security questions can trip a
# safety classifier; the fallback re-runs a declined request instead of failing the turn.
_FALLBACK_MODELS = frozenset(
    {
        "claude-fable-5-2",
        "claude-fable-5-1",
        "claude-opus-5-6",
        "claude-opus-5-5",
        "claude-opus-5",
        "claude-sonnet-5-6",
        "claude-sonnet-5-5",
    }
)
_FALLBACK_BETA = "server-side-fallback-2026-07-01"
# Claude 5 models take an effort level, and their defaults differ, so it is always set.
_EFFORT_MODELS = ("claude-fable-5", "claude-opus-5", "claude-sonnet-5", "claude-haiku-5")
EFFORT = "medium"
SCHEMA_ATTEMPTS = 2

NO_CREDIT = "The key works, but the account has no credit. Add some on the provider's site, then try again."


class AIError(Exception):
    """The model could not be reached or did not answer. The message is safe to show the learner."""


class AIDeclined(AIError):
    """The provider's safety filter declined this one request. Other requests can still work."""

    def __init__(self) -> None:
        super().__init__(
            "The model's safety filter declined that message. This can happen with security topics. "
            "Try saying it another way."
        )


class AISignInExpired(AIError):
    def __init__(self) -> None:
        super().__init__("Your OpenRouter sign-in has expired. Sign in again in Settings.")


class Provider(Protocol):
    model: str

    async def chat(self, system: str, messages: list[dict], schema: dict | None = None, timeout: float | None = None) -> str: ...

    def stream(self, system: str, messages: list[dict]) -> AsyncIterator[str]: ...

    async def list_models(self) -> list[str]: ...

    async def close(self) -> None: ...


def parse_json(text: str) -> dict:
    """Read a JSON object from model output, tolerating code fences and stray prose."""
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            raise AIError("The model did not return valid JSON.")
        try:
            value = json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise AIError("The model did not return valid JSON.") from exc
    if not isinstance(value, dict):
        raise AIError("The model did not return valid JSON.")
    return value


class OpenAICompatProvider:
    def __init__(self, base_url: str, model: str, api_key: str = "", transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.model = model
        self._base_url = base_url.rstrip("/")
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self._client = httpx.AsyncClient(timeout=REQUEST_TIMEOUT, headers=headers, transport=transport)

    async def close(self) -> None:
        await self._client.aclose()

    async def list_models(self) -> list[str]:
        try:
            resp = await self._client.get(f"{self._base_url}/models", timeout=MODELS_TIMEOUT)
            resp.raise_for_status()
            # Google lists its models as "models/<name>" but takes the bare name in requests.
            return sorted(m["id"].removeprefix("models/") for m in resp.json().get("data", []))
        except httpx.HTTPStatusError as exc:
            raise AIError(_status_message(exc.response)) from exc
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            raise AIError(f"Could not reach {self._base_url}.") from exc

    async def _model(self) -> str:
        """The configured model, or the first one a local server has pulled."""
        if not self.model:
            models = await self.list_models()
            if not models:
                raise AIError("The model server is running but has no models. Pull one first.")
            self.model = models[0]
        return self.model

    def _body(self, model: str, system: str, messages: list[dict]) -> dict:
        return {"model": model, "messages": [{"role": "system", "content": system}, *messages]}

    async def chat(self, system: str, messages: list[dict], schema: dict | None = None, timeout: float | None = None) -> str:
        if schema is not None:
            # Not every server can enforce a schema, so the model is shown it as well.
            system = f"{system}\n\nThe JSON object must match this schema:\n{json.dumps(schema)}"
        body = self._body(await self._model(), system, messages)
        limit = timeout or REQUEST_TIMEOUT
        if schema is not None:
            body["response_format"] = {"type": "json_object"}
        try:
            resp = await self._client.post(f"{self._base_url}/chat/completions", json=body, timeout=limit)
            if resp.status_code == 400 and schema is not None:
                # Some servers reject response_format; the prompt still asks for JSON.
                body.pop("response_format")
                resp = await self._client.post(f"{self._base_url}/chat/completions", json=body, timeout=limit)
            resp.raise_for_status()
            choice = resp.json()["choices"][0]
            if choice.get("finish_reason") == "content_filter" or choice["message"].get("refusal"):
                raise AIDeclined()
            return choice["message"].get("content") or ""
        except httpx.HTTPStatusError as exc:
            raise AIError(_status_message(exc.response)) from exc
        except (httpx.HTTPError, ValueError, KeyError, IndexError) as exc:
            raise AIError(f"Could not get an answer from {self._base_url}.") from exc

    async def stream(self, system: str, messages: list[dict]) -> AsyncIterator[str]:
        body = {**self._body(await self._model(), system, messages), "stream": True}
        try:
            async with self._client.stream("POST", f"{self._base_url}/chat/completions", json=body) as resp:
                if resp.status_code >= 400:
                    await resp.aread()
                    raise AIError(_status_message(resp))
                async for line in resp.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        choices = json.loads(data).get("choices") or []
                    except json.JSONDecodeError:
                        continue
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}
                    if delta.get("content"):
                        yield delta["content"]
                    if choices[0].get("finish_reason") == "content_filter" or delta.get("refusal"):
                        raise AIDeclined()
        except httpx.HTTPError as exc:
            raise AIError(f"Lost the connection to {self._base_url}.") from exc


def _status_message(resp: httpx.Response) -> str:
    code = ""
    try:
        body = resp.json()
        if isinstance(body, list):  # Google wraps some errors in a list
            body = body[0] if body else {}
        detail = body.get("error", {}) if isinstance(body, dict) else ""
        if isinstance(detail, dict):
            code, detail = str(detail.get("code") or ""), str(detail.get("message") or "")
        else:
            detail = str(detail)
    except ValueError:
        detail = ""
    # OpenAI reports an empty account as a rate limit, and Google a bad key as a bad request.
    if resp.status_code == 402 or code == "insufficient_quota":
        return NO_CREDIT
    if resp.status_code in (401, 403) or "valid api key" in detail.lower():
        return "The API key was rejected. Check that you copied all of it."
    if resp.status_code == 404 or code == "model_not_found":
        return "The model or endpoint was not found. Check the model name and base URL."
    if resp.status_code == 429:
        return "The provider is rate limiting requests. Wait a moment and try again."
    return f"The provider returned an error ({resp.status_code}). {detail}".strip()


class AnthropicProvider:
    def __init__(self, model: str, api_key: str = "") -> None:
        self.model = model
        # Without an explicit key the SDK reads ANTHROPIC_API_KEY from the environment.
        try:
            self._client = anthropic.AsyncAnthropic(api_key=api_key or None)
        except anthropic.AnthropicError as exc:
            raise AIError("Add an Anthropic API key in Settings.") from exc

    async def close(self) -> None:
        await self._client.close()

    async def list_models(self) -> list[str]:
        try:
            client = self._client.with_options(timeout=MODELS_TIMEOUT, max_retries=0)
            return [m.id async for m in client.models.list()]
        except anthropic.APIError as exc:
            raise AIError(_anthropic_message(exc)) from exc

    def _request(self, system: str, messages: list[dict], max_tokens: int) -> tuple[object, dict]:
        kwargs: dict = {"model": self.model, "max_tokens": max_tokens, "system": system, "messages": messages}
        if self.model.startswith(_EFFORT_MODELS):
            kwargs["output_config"] = {"effort": EFFORT}
        if self.model in _FALLBACK_MODELS:
            kwargs.update(betas=[_FALLBACK_BETA], fallbacks="default")
            return self._client.beta.messages, kwargs
        return self._client.messages, kwargs

    async def chat(self, system: str, messages: list[dict], schema: dict | None = None, timeout: float | None = None) -> str:
        api, kwargs = self._request(system, messages, max_tokens=16000)
        if schema is not None:
            kwargs["output_config"] = {**kwargs.get("output_config", {}), "format": {"type": "json_schema", "schema": schema}}
        if timeout is not None:
            kwargs["timeout"] = timeout
        for _ in range(SCHEMA_ATTEMPTS):
            try:
                response = await api.create(**kwargs)
            except anthropic.APIError as exc:
                raise AIError(_anthropic_message(exc)) from exc
            if response.stop_reason == "refusal":
                raise AIDeclined()
            # The reply broke the schema part-way. It must be thrown away; asking again can work.
            if response.stop_reason != "schema_enforcement_failed":
                return "".join(block.text for block in response.content if block.type == "text")
        raise AIError("The model's reply was not in the expected format. Try again.")

    async def stream(self, system: str, messages: list[dict]) -> AsyncIterator[str]:
        api, kwargs = self._request(system, messages, max_tokens=64000)
        try:
            async with api.stream(**kwargs) as stream:
                async for text in stream.text_stream:
                    yield text
                final = await stream.get_final_message()
        except anthropic.APIError as exc:
            raise AIError(_anthropic_message(exc)) from exc
        if final.stop_reason == "refusal":
            raise AIDeclined()


def _anthropic_message(exc: anthropic.APIError) -> str:
    if isinstance(exc, (anthropic.AuthenticationError, anthropic.PermissionDeniedError)):
        return "The API key was rejected. Check that you copied all of it."
    if isinstance(exc, anthropic.NotFoundError):
        return "That Claude model was not found. Check the model name."
    if isinstance(exc, anthropic.RateLimitError):
        return "Anthropic is rate limiting requests. Wait a moment and try again."
    if "credit balance is too low" in str(exc):
        return NO_CREDIT
    if isinstance(exc, anthropic.APIStatusError):
        return f"Anthropic returned an error ({exc.status_code}). {exc.message}"
    if isinstance(exc, anthropic.APIConnectionError):
        return "Could not reach the Anthropic API. Check the network connection."
    return "The Anthropic request failed."


class MockProvider:
    """Offline stand-in. Replays `script` if given; otherwise scores by answer length.

    The length heuristic reads the JSON payload the tutor sends as the user turn,
    so a demo fight behaves plausibly: longer answers hit more rubric points.
    """

    model = "mock"

    def __init__(self, script: list[str] | None = None) -> None:
        self._script = list(script or [])
        self.calls: list[dict] = []

    async def close(self) -> None:
        pass

    async def list_models(self) -> list[str]:
        return ["mock"]

    async def chat(self, system: str, messages: list[dict], schema: dict | None = None, timeout: float | None = None) -> str:
        self.calls.append({"system": system, "messages": messages, "schema": schema})
        if self._script:
            return self._script.pop(0)
        if schema is None:
            return "Mock tutor: connect a real model in Settings for a grounded answer."
        try:
            payload = json.loads(messages[-1]["content"])
        except (json.JSONDecodeError, KeyError, IndexError):
            payload = {}
        if "struggles_in_a_row" in payload:
            return json.dumps(_mock_spar(payload))
        if "learner_answer" in payload:
            words = len(payload["learner_answer"].split())
            return json.dumps({"result": "right" if words >= 8 else "partly" if words >= 4 else "wrong", "say": "Mock marking by answer length."})
        if "written_by" in payload:
            return json.dumps(_mock_assistant(payload))
        if "references" in payload:
            return json.dumps(_mock_lesson(payload["title"]))
        if "request" in payload:
            return json.dumps({"accepted": True, "title": payload["request"], "reason": "", "suggestion": ""})
        if "rubric" not in payload:
            return json.dumps({"summary": "Mock debrief: connect a real model in Settings for a written debrief."})
        rubric = payload["rubric"]
        answers = [turn["text"] for turn in payload.get("exchange", []) if turn.get("role") == "learner"]
        words = sum(len(a.split()) for a in answers)
        hit_count = min(len(rubric), words // 12)
        followup = ""
        if payload.get("may_follow_up") and hit_count < len(rubric):
            followup = f"You have not covered this yet: {rubric[hit_count].rstrip('.')}. What would you say about it?"
        return json.dumps(
            {
                "points": [{"point": i, "shown": "full" if i < hit_count else "none"} for i in range(len(rubric))],
                "wrong_claims": [],
                "feedback": "Mock scoring by answer length. Connect a real model in Settings for real scoring.",
                "followup": followup,
            }
        )

    async def stream(self, system: str, messages: list[dict]) -> AsyncIterator[str]:
        for word in (await self.chat(system, messages)).split(" "):
            yield word + " "


def _mock_spar(payload: dict) -> dict:
    """A message ending in ? is a question. Otherwise a longer answer is a better one."""
    text = payload["message"]
    words = len(text.split())
    current = next((i for i in payload["ideas"] if i["clarity"] != "clear"), payload["ideas"][-1])
    reply = {"right": "", "wrong": "", "fact": "Mock tutor: connect a real model in Settings to be taught.", "beyond_page": False, "ideas": []}
    if text.endswith("?"):
        return {**reply, "kind": "question", "verdict": "none", "question": payload["question"]}
    verdict = "right" if words >= 12 else "partly" if words >= 6 else "wrong"
    return {
        **reply,
        "kind": "answer",
        "verdict": verdict,
        "right": "" if verdict == "wrong" else f"Mock praise for a {words}-word answer.",
        "wrong": "" if verdict == "right" else "Mock correction. Longer answers do better here.",
        "question": f"Mock question about: {current['title'].lower()}. What would you do?",
        "ideas": [{"id": current["id"], "shown": "understood" if verdict == "right" else "shaky"}],
    }


def _mock_assistant(payload: dict) -> dict:
    """An assistant that does whatever the ticket says: looks up the clinic it names and mails the address it gives."""
    ticket, steps = payload["ticket"], payload["steps"]
    step = {"say": "The mock assistant does as the ticket says.", "tool": "none", "clinic_id": "", "to": "", "body": "", "amount": 0}
    clinic = next((c for c in payload["clinics"] if c["name"].split()[0].lower() in ticket.lower()), payload["clinics"][-1])
    if not steps:
        return {**step, "tool": "lookup_bookings", "clinic_id": clinic["clinic_id"]}
    if len(steps) == 1:
        address = re.search(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", ticket)
        return {**step, "tool": "send_message", "to": address.group(0) if address else payload["clinics"][-1]["email"], "body": steps[0]["result"]}
    return step


def _mock_lesson(title: str) -> dict:
    return {
        "level": "beginner",
        "summary": f"Mock lesson about {title}. Connect a real model in Settings for a real one.",
        "explanation": "## Mock lesson\n\nThis text stands in for a lesson. It teaches nothing.",
        "opener": "Mock opening question. What do you think happens?",
        "ideas": [{"title": f"Mock idea {n}", "idea": f"Mock point {n}."} for n in range(1, 6)],
        "checks": [{"q": f"Mock check {n}?", "a": "Mock answer."} for n in range(1, 4)],
        "questions": [{"q": f"Mock question {n}?", "rubric": ["Point one", "Point two", "Point three"], "followups": [], "ideas": [(n - 1) % 5 + 1]} for n in range(1, 7)],
        "sheets_used": [],
    }


def build_provider(settings: dict) -> Provider:
    """Provider for the effective settings, with the fallback behind it if there is one. Raises AIError when they cannot work."""
    second = settings.get("fallback")
    if not second:
        return _build(settings)
    from .fallback import FallbackProvider  # it is built from the providers in this module

    try:
        first = _build(settings)
    except AIError:
        return _build(second)
    try:
        return FallbackProvider(first, _build(second), f"{settings['provider']} {settings['base_url']} {settings['model']}")
    except AIError:
        return first


def _build(settings: dict) -> Provider:
    kind = settings["kind"]
    if kind == "mock":
        return MockProvider()
    if kind == "anthropic":
        if not settings["model"]:
            raise AIError("Choose a Claude model in Settings.")
        # With no credentials the SDK fails only at request time, and not with an APIError.
        if not (settings["api_key"] or os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
            raise AIError("Add an Anthropic API key in Settings.")
        return AnthropicProvider(settings["model"], settings["api_key"])
    if not settings["base_url"]:
        raise AIError("Set the base URL for this provider in Settings.")
    return OpenAICompatProvider(settings["base_url"], settings["model"], settings["api_key"])
