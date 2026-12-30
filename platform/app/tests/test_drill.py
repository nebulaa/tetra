import asyncio
import json
import random
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

import commands
import content
import db
import drill
import game
import main
import path
import quickcheck
from ai.providers import AIDeclined, MockProvider

client = TestClient(main.app)
TOPIC = "foundations.basics.linux-git-http"
LATER = "foundations.systems.networking"
PLAIN = "cloud.iam.policy-evaluation"


@pytest.mark.parametrize(
    ("typed", "accepted"),
    [
        ("ls -al /etc/app/", "ls -la /etc/app"),
        ("ls -l -a /etc/app", "ls -la /etc/app"),
        ("  ls   /etc/app -la", "ls -la /etc/app"),
        ("ls -lah /etc/app", "ls -la /etc/app"),
        ("echo -n 'hunter2'|base64", "echo -n hunter2 | base64"),
        ("curl -H 'A: b' -i https://x.test/", 'curl -i -H "A: b" https://x.test'),
    ],
)
def test_the_same_command_can_be_typed_in_many_ways(typed, accepted):
    assert commands.compare(typed, [accepted], ["-h"]) == ""


@pytest.mark.parametrize(
    ("typed", "says"),
    [
        ("", "Type a command"),
        ("cat /etc/app", "cat is not the command"),
        ("ls /etc/app", "2 options are missing"),
        ("ls -l /etc/app", "An option is missing"),
        ("ls -lat /etc/app", "does not expect -t"),
        ("ls -la /etc", "what you give it to work on"),
        ("ls -la /etc/app; rm x", "What comes after it"),
    ],
)
def test_a_wrong_command_is_told_what_is_off(typed, says):
    assert says in commands.compare(typed, ["ls -la /etc/app"], [])


def test_real_variants_of_the_foundations_commands():
    """Each line was tried by a reviewer. Right ones were refused and broken ones let through before."""
    cards = {card["accept"][0]: card for piles in drill.WRITTEN.values() for card in piles["terminal"]}
    right = {
        "ls -la /etc/app": ["ls --all -l /etc/app", "/bin/ls -la /etc/app", "sudo ls -la /etc/app"],
        "grep -rn password .": ["grep --recursive --line-number password .", "grep -rn -e password .", "grep -rnw password .", "grep -rn --color password ."],
        "chmod 600 id_ed25519": ["sudo chmod 600 id_ed25519", "chmod u=rw,og= id_ed25519", "chmod 0600 ./id_ed25519"],
        "curl -i https://app.acme.example/health": ["curl -i -X GET https://app.acme.example/health", "curl -iL https://app.acme.example/health", "curl --show-headers https://app.acme.example/health"],
        "ss -tlnp": ["ss --tcp --listening --numeric --processes", "/usr/sbin/ss -tlnp"],
        "dig app.acme.example": ["dig +short app.acme.example a", "dig -t A app.acme.example.", "dig @1.1.1.1 app.acme.example"],
        "curl -v https://app.acme.example": ["curl -vvv https://app.acme.example/", "curl -v -o /dev/null https://app.acme.example"],
        "echo -n hunter2 | base64": ["echo -n hunter2 | base64 -w0"],
        "grep result=fail auth.log": ["grep -E result=fail auth.log", "grep result=fail < auth.log", "cat ./auth.log | grep result=fail"],
        "grep -c result=fail auth.log": ["grep --count result=fail auth.log", "cat auth.log | grep result=fail | wc -l"],
        "tail -f auth.log": ["tail -n 20 -f auth.log", "tail -n0 -f auth.log", "sudo tail -F ./auth.log"],
    }
    for first, lines in right.items():
        for line in lines:
            assert drill._run(cards[first], line)["result"] == "right", line
    broken = {
        "echo -n hunter2 | base64": ["echo hunter2 -n | base64"],
        "chmod 600 id_ed25519": ["chmod 600 id_ed25519/"],
        "tail -f auth.log": ["tail -f auth.log/"],
        "curl -i https://app.acme.example/health": ["curl -i https://app.acme.example/health/"],
    }
    for first, lines in broken.items():
        for line in lines:
            assert drill._run(cards[first], line).get("retry"), line
    sums = next(card for card in cards.values() if "shasum -a 256 release.tar.gz" in card["accept"])
    for line in ("shasum 256 -a release.tar.gz", "openssl -sha256 dgst release.tar.gz"):
        assert drill._run(sums, line).get("retry"), line
    header = next(card for card in cards.values() if "Authorization: Bearer wrong" in card["accept"][0])
    assert drill._run(header, 'curl -isS -H"authorization: Bearer wrong" https://api.acme.example/me')["result"] == "right"
    assert drill._run(header, 'curl -H -i "Authorization: Bearer wrong" https://api.acme.example/me').get("retry")


@pytest.mark.parametrize(
    ("typed", "accepted", "same"),
    [
        ("aws s3api get-bucket-policy --region eu-west-1 --bucket=logs", "aws s3api get-bucket-policy --bucket logs", True),
        ("aws ec2 describe-instances --instance-ids i-1 i-2 --output json", "aws ec2 describe-instances --instance-ids i-1 i-2", True),
        ("aws s3api get-bucket-policy --bucket other", "aws s3api get-bucket-policy --bucket logs", False),
        ("aws --profile prod iam list-users", "aws iam list-users", True),
        ("kubectl get pods -n=shop", "kubectl get pods -n shop", True),
        ("sort < a.txt | uniq -c", "sort a.txt | uniq -c", True),
        ("curl https://x.test -b sid=1", "curl --cookie sid=1 https://x.test", True),
        ("conftest test -p ./policy plan.json", "conftest test --policy policy plan.json", True),
        ("kubectl get po --namespace=shop -o yaml", "kubectl -n shop get pods --output yaml", True),
        ("kubectl get pods -n other", "kubectl get pods -n shop", False),
        ("docker run --cap-drop=ALL --user 1000 --rm app", "docker run --rm -u 1000 --cap-drop ALL app", True),
        ("docker run app --rm", "docker run --rm app", False),
        ("docker build . -t app:1", "docker build -t app:1 .", True),
        ("trivy image --severity CRITICAL,HIGH app:1", "trivy image -s HIGH,CRITICAL app:1", True),
        ("git log --patch -S 'AKIA' --all", "git log -p --all -SAKIA", True),
        ("git commit -m fix -S", "git commit -S -m fix", True),
        ("cut -d. -f2 token", "cut -d '.' --fields=2 token", True),
        ("terraform plan -out=x", "terraform plan -out=x", True),
        ("terraform plan -tuo=x", "terraform plan -out=x", False),
        ("cat a.json | jq -r .id", "jq --raw-output .id a.json", True),
    ],
)
def test_the_tools_of_the_other_tracks(typed, accepted, same):
    assert (commands.compare(typed, [accepted], []) == "") is same


def test_word_options_are_not_split_into_letters():
    assert commands.compare("find . -mane x", ["find . -name x"], []) != ""


def test_an_open_quote_is_a_nudge_and_not_a_crash():
    body = client.post(f"/api/drill/{TOPIC}/terminal/0", json={"text": "ls 'oops"}).json()
    assert body["retry"] is True and "quote" in body["say"]


def test_every_accepted_command_and_order_passes_its_own_card():
    for topic_id, piles in drill.WRITTEN.items():
        for n, card in enumerate(piles["terminal"]):
            for line in card["accept"]:
                assert drill._run(card, line)["result"] == "right", (topic_id, n, line)
        for card in piles["order"]:
            assert sorted(drill._shuffled(card["steps"])) == sorted(card["steps"]) and drill._shuffled(card["steps"]) != card["steps"]


def test_every_curriculum_topic_has_a_drill():
    for topic in content.all_topics():
        dealt = drill.deal(topic["id"], random.Random(1))
        kinds = [card["kind"] for card in dealt["cards"]]
        assert kinds.count("explain") == 1 and kinds.count("choice") >= 3, topic["id"]
        assert all(card.get("passage", "x") for card in dealt["cards"])
    assert {t["id"] for t in content.all_topics()} == set(drill.WRITTEN)
    assert all(piles["order"] for piles in drill.WRITTEN.values())


def test_a_deal_mixes_kinds_and_brings_back_earlier_topics():
    cards = drill.deal(LATER, random.Random(1))["cards"]
    assert {card["kind"] for card in cards} == {"choice", "order", "terminal", "explain"}
    choices = [card["topic_id"] for card in cards if card["kind"] == "choice"]
    assert choices.count(LATER) == 2 and set(choices) - {LATER} <= set(drill._earlier(LATER))


def test_a_deal_carries_no_answers():
    text = json.dumps(client.get(f"/api/drill/{TOPIC}").json())
    for card in drill.WRITTEN[TOPIC]["terminal"]:
        assert card["hint"] not in text and card["why"] not in text
    shown = {"kind", "topic_id", "n", "q", "options", "seconds", "steps", "passage"}
    assert all(set(card) <= shown for card in json.loads(text)["cards"])
    assert not any(json.dumps(card["steps"]) in text for card in drill.WRITTEN[TOPIC]["order"])


def test_choice_and_order_are_marked_with_the_reason():
    question = quickcheck.QUIZZES[TOPIC][0]
    right = client.post(f"/api/drill/{TOPIC}/choice/0", json={"text": question["right"]}).json()
    assert right == {"result": "right", "say": question["why"], "answer": question["right"]}
    assert client.post(f"/api/drill/{TOPIC}/choice/0", json={}).json()["result"] == "wrong"
    steps = drill.WRITTEN[TOPIC]["order"][0]["steps"]
    assert client.post(f"/api/drill/{TOPIC}/order/0", json={"steps": steps}).json()["result"] == "right"
    wrong = client.post(f"/api/drill/{TOPIC}/order/0", json={"steps": steps[::-1]}).json()
    assert wrong["result"] == "wrong" and wrong["steps"] == steps


def test_a_wrong_command_can_be_tried_again_without_seeing_the_answer():
    wrong = client.post(f"/api/drill/{TOPIC}/terminal/0", json={"text": "ls"}).json()
    assert wrong["retry"] is True and "answer" not in wrong and "output" not in wrong
    given_up = client.post(f"/api/drill/{TOPIC}/terminal/0", json={"text": ""}).json()
    assert given_up["result"] == "wrong" and given_up["answer"] == "ls -la /etc/app" and "retry" not in given_up


async def test_own_words_are_judged_by_the_model():
    provider = MockProvider([json.dumps({"result": "partly", "say": "You left out the review."})])
    reply = await drill.mark(TOPIC, "explain", 0, "nobody pushes directly", [], provider)
    assert reply == {"result": "partly", "say": "You left out the review.", "answer": content.find_topic(TOPIC)["checks"][0]["a"]}
    assert "nobody pushes directly" in provider.calls[0]["messages"][0]["content"]


async def test_own_words_without_a_usable_model_are_compared_by_the_learner():
    answer = content.find_topic(TOPIC)["checks"][0]["a"]
    assert await drill.mark(TOPIC, "explain", 0, "words", [], None) == {"result": None, "say": "", "answer": answer}
    broken = await drill.mark(TOPIC, "explain", 0, "words", [], MockProvider(['{"result": "great"}']))
    assert broken["result"] is None and broken["answer"] == answer


async def test_a_model_that_hangs_does_not_hold_up_the_drill(monkeypatch):
    class Hangs(MockProvider):
        async def chat(self, *args, **kwargs):
            await asyncio.sleep(60)

    monkeypatch.setattr(drill, "MODEL_SECONDS", 0.05)
    reply = await asyncio.wait_for(drill.mark(TOPIC, "explain", 0, "words", [], Hangs()), 5)
    assert reply["result"] is None and "not answering" in reply["say"] and reply["answer"]


async def test_a_declined_answer_can_be_reworded():
    class Declines(MockProvider):
        async def chat(self, *args, **kwargs):
            raise AIDeclined()

    with pytest.raises(drill.DrillError) as caught:
        await drill.mark(TOPIC, "explain", 0, "words", [], Declines())
    assert caught.value.status == 422


def test_finishing_pays_once_a_day_for_each_topic_and_checks_nothing_off():
    assert client.post(f"/api/drill/{TOPIC}/finish").json()["xp_awarded"] == game.DRILL_XP
    assert client.post(f"/api/drill/{TOPIC}/finish").json()["xp_awarded"] == 0
    assert client.post(f"/api/drill/{PLAIN}/finish").json()["xp_awarded"] == game.DRILL_XP
    assert db.total_xp() == 2 * game.DRILL_XP and path.checked_off(db.cleared()) == set()


def test_finishing_twice_at_once_pays_once():
    with ThreadPoolExecutor(8) as pool:
        assert sum(pool.map(lambda _: db.pay_drill(TOPIC, 20), range(16))) == 1


def test_a_passage_holds_the_answer_it_is_asked_about():
    passages = dict(drill._readable(content.find_topic("foundations.systems.cryptography")))
    assert "signature is made with a private key" in passages[2]


def test_answering_counts_as_an_active_day():
    client.post(f"/api/drill/{TOPIC}/choice/0", json={"text": ""})
    assert db.active_days() == {db.now().date()}


@pytest.mark.parametrize("where", ["choice/3", "order/9", "terminal/-1", "guess/0"])
def test_cards_that_do_not_exist(where):
    assert client.post(f"/api/drill/{TOPIC}/{where}", json={}).status_code == 404


def test_topics_without_a_drill():
    assert client.get("/api/drill/nope.nope.nope").status_code == 404
    assert client.get("/api/drill/workshop.nope").status_code == 404
    assert client.post("/api/drill/nope.nope.nope/finish").status_code == 404


@pytest.mark.parametrize(
    ("build", "raw"),
    [
        (drill._build_order, {"q": "x", "why": "y", "steps": ["a", "b"]}),
        (drill._build_order, {"q": "x", "why": "y", "steps": ["a", "a", "b"]}),
        (drill._build_terminal, {"q": "x", "why": "y", "hint": "z"}),
        (drill._build_terminal, {"q": "x", "why": "y", "hint": "z", "accept": ["ls 'x"]}),
    ],
)
def test_a_badly_written_card_is_refused(build, raw):
    with pytest.raises(ValueError):
        build(raw)
