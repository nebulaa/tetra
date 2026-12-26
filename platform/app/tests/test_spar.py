import json

import pytest

import ai
import backup
import content
import db
import spar
from ai.providers import AIDeclined, AIError, MockProvider

TOPIC = "cloud.iam.policy-evaluation"
WITHOUT_IDEAS = "cloud.iam.roles-and-sts"
FIRST, SECOND = (i["id"] for i in content.find_topic(TOPIC)["ideas"][:2])

pytestmark = pytest.mark.usefixtures("open_path")


def says(kind="answer", verdict="right", ideas=None, **words):
    reply = {"right": "You reasoned from the default.", "wrong": "", "fact": "A fact.", "question": "And now?", "beyond_page": False}
    shown = [{"id": k, "shown": v} for k, v in (ideas or {}).items()]
    return json.dumps({**reply, "kind": kind, "verdict": verdict, "ideas": shown, **words})


async def play(*script, text="my answer"):
    """Send one message per scripted reply. Returns the last view and the provider."""
    provider = MockProvider(list(script))
    for _ in script:
        view = await spar.reply(TOPIC, text, len(spar.view(TOPIC)["turns"]), provider)
    return view, provider


def clarity(view, idea=FIRST):
    return next(i["clarity"] for i in view["ideas"] if i["id"] == idea)


def test_a_new_spar_opens_with_the_topics_question_and_saves_nothing():
    view = spar.view(TOPIC)
    assert view["turns"] == [{"role": "tutor", "question": content.find_topic(TOPIC)["opener"]}]
    assert {i["clarity"] for i in view["ideas"]} == {"unseen"} and view["ready"] is False
    assert db.get_spar(TOPIC) is None


async def test_an_idea_turns_clear_only_on_a_later_question():
    view, _ = await play(says(ideas={FIRST: "understood"}))
    assert clarity(view) == "shaky" and view["turns"][-1]["cleared"] == []
    view, _ = await play(says(ideas={FIRST: "understood"}))
    assert clarity(view) == "clear" and len(view["turns"][-1]["cleared"]) == 1
    assert view["turns"][-1]["turned_around"] == []


async def test_getting_it_right_after_getting_it_wrong_is_marked():
    view, _ = await play(says(verdict="wrong", right="", wrong="No.", ideas={FIRST: "shaky"}), text="first try")
    view, _ = await play(says(ideas={FIRST: "understood"}), text="second try")
    assert len(view["turns"][-1]["turned_around"]) == 1
    saved = db.get_spar(TOPIC)["ideas"][FIRST]
    assert (saved["first"], saved["best"]) == ("first try", "second try")


@pytest.mark.parametrize("kind, verdict", [("answer", "wrong"), ("stuck", "none"), ("question", "none")])
async def test_a_generous_model_cannot_clear_an_idea_without_a_good_answer(kind, verdict):
    await play(says(ideas={FIRST: "shaky"}))
    view, _ = await play(says(kind=kind, verdict=verdict, ideas={FIRST: "understood"}))
    assert clarity(view) == "shaky"


async def test_a_clear_idea_goes_back_to_shaky_when_a_later_answer_contradicts_it():
    good = says(ideas={FIRST: "understood"})
    view, _ = await play(good, good, says(verdict="partly", ideas={FIRST: "shaky"}))
    assert clarity(view) == "shaky"


async def test_asking_a_question_changes_nothing_and_may_go_beyond_the_page():
    view, _ = await play(says(kind="question", verdict="right", beyond_page=True, question="", ideas={FIRST: "understood"}))
    last = view["turns"][-1]
    assert (last["verdict"], last["beyond_page"], clarity(view)) == ("none", True, "unseen")
    assert last["question"] == view["turns"][0]["question"], "the open question stays open"


async def test_only_a_question_can_go_beyond_the_page():
    view, _ = await play(says(beyond_page=True))
    assert view["turns"][-1]["beyond_page"] is False


async def test_the_model_is_told_how_the_learner_is_doing():
    bad = says(verdict="wrong", ideas={FIRST: "shaky"})
    _, provider = await play(bad, says(kind="stuck", verdict="none"), says(kind="question", verdict="none"), says(), says())
    sent = [json.loads(call["messages"][0]["content"]) for call in provider.calls]
    assert [p["struggles_in_a_row"] for p in sent] == [0, 1, 2, 2, 0]
    assert sent[1]["ideas"][0] == {**content.find_topic(TOPIC)["ideas"][0], "clarity": "shaky", "got_wrong_earlier": True, "lost_on_in_a_fight": False}
    assert sent[1]["conversation"][-1]["verdict"] == "wrong" and sent[1]["question"] == "And now?"


async def test_most_ideas_clear_means_ready_for_the_gremlin():
    ids = [i["id"] for i in content.find_topic(TOPIC)["ideas"]]
    three, four = ({i: "understood" for i in ids[:n]} for n in (3, 4))
    view, _ = await play(says(ideas=four), says(ideas=three))
    assert view["ready"] is False
    view, _ = await play(says(ideas=four))
    assert view["ready"] is True


@pytest.mark.parametrize(
    "reply",
    ["not json", says(kind="chat"), says(verdict="none"), says(right="", wrong="", fact=" ")],
)
async def test_an_unusable_reply_loses_nothing(reply):
    await play(says())
    before = spar.view(TOPIC)
    with pytest.raises(spar.SparError, match="Nothing was lost"):
        await play(reply)
    assert spar.view(TOPIC) == before


async def test_unknown_and_contradictory_evidence_is_not_counted():
    mixed = json.loads(says(ideas={"made-up": "understood"}))
    mixed["ideas"] += [{"id": FIRST, "shown": "shaky"}, {"id": FIRST, "shown": "understood"}, "junk"]
    view, _ = await play(says(ideas={FIRST: "understood"}), json.dumps(mixed))
    assert clarity(view) == "shaky" and set(db.get_spar(TOPIC)["ideas"]) == {FIRST}


@pytest.mark.parametrize("error, status", [(AIDeclined(), 422), (AIError("The provider is down."), 502)])
async def test_a_failed_model_saves_nothing(error, status):
    class Failing(MockProvider):
        async def chat(self, *args, **kwargs):
            raise error

    with pytest.raises(spar.SparError) as caught:
        await spar.reply(TOPIC, "my answer", 1, Failing())
    assert caught.value.status == status and db.get_spar(TOPIC) is None


async def test_a_message_sent_twice_is_answered_once():
    class Raced(MockProvider):
        async def chat(self, *args, **kwargs):
            if not self.calls:
                self.calls.append({})
                await spar.reply(TOPIC, "my answer", 1, MockProvider([says()]))
            return says()

    with pytest.raises(spar.SparError) as caught:
        await spar.reply(TOPIC, "my answer", 1, Raced())
    assert caught.value.status == 409 and len(spar.view(TOPIC)["turns"]) == 3
    with pytest.raises(spar.SparError, match="moved on"):
        await spar.reply(TOPIC, "my answer", 1, MockProvider([says()]))


@pytest.mark.parametrize(
    "topic, text, status",
    [("nope", "x", 404), (WITHOUT_IDEAS, "x", 409), (TOPIC, "  ", 400), (TOPIC, "x" * 4001, 400)],
)
async def test_messages_that_cannot_be_sent(monkeypatch, topic, text, status):
    monkeypatch.setitem(content.find_topic(WITHOUT_IDEAS), "ideas", [])
    with pytest.raises(spar.SparError) as caught:
        await spar.reply(topic, text, 1, MockProvider())
    assert caught.value.status == status


async def test_a_spar_travels_in_the_archive():
    view, _ = await play(says(ideas={FIRST: "understood"}))
    archive = backup.make_archive()
    await play(says(ideas={FIRST: "understood"}))
    backup.restore_archive(archive)
    assert spar.view(TOPIC) == view


def test_a_spar_over_the_api():
    from fastapi.testclient import TestClient

    import main

    with TestClient(main.app) as client:
        client.put("/api/ai/settings", json={"provider": "mock"})
        opened = client.get(f"/api/spar/{TOPIC}").json()
        text = "Nothing happens for them because the request is denied unless some policy allows it first"
        for turns in (1, 3):
            view = client.post(f"/api/spar/{TOPIC}", json={"text": text, "seen_turns": turns}).json()
        assert view["ideas"][0]["clarity"] == "clear" and len(view["turns"]) == 5
        assert opened["ideas"][0]["clarity"] == "unseen"
        assert client.get("/api/spar/nope").status_code == 404

        ai.save_settings("custom", "m", "http://127.0.0.1:9/v1", "")
        main._status = None
        assert client.post(f"/api/spar/{TOPIC}", json={"text": "x", "seen_turns": 5}).status_code == 503


async def test_losing_a_fight_makes_a_clear_idea_shaky_until_it_is_shown_again():
    good = says(ideas={FIRST: "understood"})
    await play(good, good)
    spar.bring_back(TOPIC, [FIRST])
    assert clarity(spar.view(TOPIC)) == "shaky" and db.get_spar(TOPIC)["lost_on"] == [FIRST]
    view, _ = await play(good)
    assert clarity(view) == "clear" and db.get_spar(TOPIC)["lost_on"] == []
    assert len(view["turns"][-1]["turned_around"]) == 1


async def test_sparring_makes_the_day_count():
    await play(says())
    assert db.active_days() == {db.now().date()}
