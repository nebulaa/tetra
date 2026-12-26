import json

import anthropic
import httpx
import httpx2  # the Anthropic SDK's HTTP client
import pytest

from ai.providers import AIDeclined, AIError, AnthropicProvider, MockProvider, OpenAICompatProvider, build_provider, parse_json


def _provider(handler, model="m1", key="sk-test"):
    return OpenAICompatProvider("http://llm.test/v1", model, key, transport=httpx.MockTransport(handler))


def _completion(text):
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})


async def test_chat_sends_system_then_messages_with_bearer_key():
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["auth"] = request.headers.get("authorization")
        seen["body"] = json.loads(request.content)
        return _completion("hello")

    reply = await _provider(handler).chat("be brief", [{"role": "user", "content": "hi"}])
    assert reply == "hello"
    assert seen["url"] == "http://llm.test/v1/chat/completions"
    assert seen["auth"] == "Bearer sk-test"
    assert seen["body"] == {
        "model": "m1",
        "messages": [{"role": "system", "content": "be brief"}, {"role": "user", "content": "hi"}],
    }


async def test_json_mode_is_requested_and_dropped_if_the_server_rejects_it():
    bodies = []

    def handler(request):
        body = json.loads(request.content)
        bodies.append(body)
        if "response_format" in body:
            return httpx.Response(400, json={"error": {"message": "unsupported"}})
        return _completion('{"score": 70}')

    reply = await _provider(handler).chat("s", [{"role": "user", "content": "u"}], schema={"type": "object"})
    assert parse_json(reply) == {"score": 70}
    assert bodies[0]["response_format"] == {"type": "json_object"}
    assert "response_format" not in bodies[1]


async def test_an_unset_model_resolves_to_the_first_one_the_server_lists():
    def handler(request):
        if request.url.path.endswith("/models"):
            return httpx.Response(200, json={"data": [{"id": "qwen"}, {"id": "llama"}]})
        return _completion(json.loads(request.content)["model"])

    assert await _provider(handler, model="", key="").chat("s", []) == "llama"


async def test_a_rejected_key_becomes_a_message_for_the_learner():
    provider = _provider(lambda request: httpx.Response(401, json={"error": {"message": "bad key"}}))
    with pytest.raises(AIError, match="API key was rejected"):
        await provider.chat("s", [])


@pytest.mark.parametrize(
    "status, body, expected",
    [
        (400, [{"error": {"code": 400, "message": "Please pass a valid API key"}}], "key was rejected"),
        (429, {"error": {"code": "insufficient_quota", "message": "You exceeded your quota"}}, "no credit"),
        (402, {"error": {"message": "Insufficient credits"}}, "no credit"),
        (429, {"error": {"code": "rate_limit_exceeded", "message": "slow down"}}, "rate limiting"),
        (400, {"error": {"code": "model_not_found", "message": "no such model"}}, "was not found"),
        (500, None, r"error \(500\)"),
    ],
)
async def test_each_way_a_connection_fails_is_explained(status, body, expected):
    response = httpx.Response(status, json=body) if body else httpx.Response(status, text="oops")
    with pytest.raises(AIError, match=expected):
        await _provider(lambda request: response).chat("s", [])


async def test_an_unreachable_server_is_an_ai_error():
    def handler(request):
        raise httpx.ConnectError("refused")

    with pytest.raises(AIError, match="llm.test"):
        await _provider(handler).list_models()


async def test_stream_yields_text_deltas_until_done():
    lines = [
        'data: {"choices":[{"delta":{"role":"assistant"}}]}',
        'data: {"choices":[{"delta":{"content":"Hel"}}]}',
        "",
        'data: {"choices":[{"delta":{"content":"lo"}}]}',
        "data: [DONE]",
        'data: {"choices":[{"delta":{"content":"ignored"}}]}',
    ]
    provider = _provider(lambda request: httpx.Response(200, text="\n".join(lines)))
    assert "".join([chunk async for chunk in provider.stream("s", [])]) == "Hello"


def test_parse_json_tolerates_fences_and_prose():
    assert parse_json('```json\n{"score": 5}\n```') == {"score": 5}
    assert parse_json('Sure. {"score": 5} Done.') == {"score": 5}
    with pytest.raises(AIError):
        parse_json("no json here")
    with pytest.raises(AIError):
        parse_json("[1, 2]")


def test_build_provider_refuses_settings_that_cannot_work():
    with pytest.raises(AIError, match="base URL"):
        build_provider({"kind": "openai", "base_url": "", "model": "x", "api_key": ""})
    assert isinstance(build_provider({"kind": "mock", "base_url": "", "model": "", "api_key": ""}), MockProvider)


async def test_mock_scores_longer_answers_higher():
    mock = MockProvider()

    async def score(answer):
        payload = {"rubric": ["a", "b", "c"], "exchange": [{"role": "learner", "text": answer}], "may_follow_up": True}
        return parse_json(await mock.chat("s", [{"role": "user", "content": json.dumps(payload)}], schema={}))

    short, long = await score("too short"), await score("word " * 40)
    assert {p["shown"] for p in short["points"]} == {"none"} and short["followup"]
    assert {p["shown"] for p in long["points"]} == {"full"} and long["followup"] == ""


async def test_google_model_names_lose_their_prefix():
    provider = _provider(lambda request: httpx.Response(200, json={"data": [{"id": "models/gemini-4-carbon"}]}))
    assert await provider.list_models() == ["gemini-4-carbon"]


async def test_an_error_wrapped_in_a_list_still_becomes_a_message():
    provider = _provider(lambda request: httpx.Response(400, json=[{"error": {"message": "Bad thing."}}]))
    with pytest.raises(AIError, match="Bad thing"):
        await provider.chat("s", [])


@pytest.mark.parametrize(
    "choice",
    [
        {"finish_reason": "content_filter", "message": {"content": "partial"}},
        {"finish_reason": "stop", "message": {"content": None, "refusal": "I can't help with that."}},
    ],
)
async def test_a_safety_filter_is_told_apart_from_a_broken_connection(choice):
    provider = _provider(lambda request: httpx.Response(200, json={"choices": [choice]}))
    with pytest.raises(AIDeclined, match="another way"):
        await provider.chat("s", [])


async def test_a_streamed_answer_can_be_cut_off_by_the_safety_filter():
    lines = ['data: {"choices":[{"delta":{"content":"Hel"}}]}', 'data: {"choices":[{"delta":{},"finish_reason":"content_filter"}]}']
    provider = _provider(lambda request: httpx.Response(200, text="\n".join(lines)))
    with pytest.raises(AIDeclined):
        [chunk async for chunk in provider.stream("s", [])]


def _claude(replies, model="claude-opus-5-6"):
    """A Claude provider whose API returns `replies` (stop_reason, text) in turn, and the requests it got."""
    seen = []

    def handler(request):
        seen.append(json.loads(request.content))
        stop, text = replies[len(seen) - 1]
        return httpx2.Response(
            200,
            json={
                "id": "msg_1", "type": "message", "role": "assistant", "model": model, "stop_reason": stop, "stop_sequence": None,
                "content": [{"type": "text", "text": text}], "usage": {"input_tokens": 1, "output_tokens": 1},
            },
        )

    provider = AnthropicProvider(model, "sk-test")
    provider._client = anthropic.AsyncAnthropic(
        api_key="sk-test", max_retries=0, http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handler))
    )
    return provider, seen


async def test_claude_is_asked_with_effort_fallback_and_schema():
    provider, seen = _claude([("end_turn", '{"score": 1}')])
    assert await provider.chat("s", [{"role": "user", "content": "u"}], {"type": "object"}) == '{"score": 1}'
    assert seen[0]["fallbacks"] == "default"
    assert seen[0]["output_config"] == {"effort": "medium", "format": {"type": "json_schema", "schema": {"type": "object"}}}


async def test_an_older_claude_model_is_not_sent_settings_it_rejects():
    provider, seen = _claude([("end_turn", "hi")], model="claude-haiku-4-5")
    await provider.chat("s", [{"role": "user", "content": "u"}])
    assert "output_config" not in seen[0] and "fallbacks" not in seen[0]


async def test_a_claude_reply_that_broke_the_schema_is_thrown_away_and_asked_again():
    provider, seen = _claude([("schema_enforcement_failed", '{"sco'), ("end_turn", '{"score": 2}')])
    assert await provider.chat("s", [{"role": "user", "content": "u"}], {"type": "object"}) == '{"score": 2}'
    provider, _ = _claude([("schema_enforcement_failed", "{")] * 2)
    with pytest.raises(AIError, match="expected format"):
        await provider.chat("s", [{"role": "user", "content": "u"}], {"type": "object"})


async def test_a_claude_account_without_credit_is_explained():
    provider, _ = _claude([])
    body = {"type": "error", "error": {"type": "invalid_request_error", "message": "Your credit balance is too low to access the API."}}
    provider._client = anthropic.AsyncAnthropic(
        api_key="k", max_retries=0,
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(lambda request: httpx2.Response(400, json=body))),
    )
    with pytest.raises(AIError, match="no credit"):
        await provider.chat("s", [{"role": "user", "content": "u"}])


async def test_a_claude_refusal_is_a_decline():
    provider, _ = _claude([("refusal", "")])
    with pytest.raises(AIDeclined):
        await provider.chat("s", [{"role": "user", "content": "u"}])


async def test_a_server_that_cannot_enforce_a_schema_is_shown_it():
    seen = []

    def handler(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}]})

    await _provider(handler).chat("Judge this.", [], {"type": "object", "title": "marker"})
    assert '"marker"' in seen[0]["messages"][0]["content"]
