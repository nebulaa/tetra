# Tetra

A local, open-source app for learning security. Practise a topic with an AI tutor that asks before it tells, then take a test that scores the depth of your answer. Topics you passed come back for review.

The home page is one screen: the topic to practise next, and your progress through the tracks.

The app runs on your machine. With an AI model connected, what you type to the tutor, in Ask and in tests is sent to that provider. Every topic links to free sources such as AWS documentation, OWASP, NIST and MITRE.

## Start

You need Docker with Compose v2. From the top folder of the repository:

```bash
./tetra           # start, and open the browser
./tetra stop      # stop; your progress is kept
./tetra update    # get the latest version and start it
./tetra logs      # see what it is doing
./tetra install   # once, to type just "tetra" from any folder
```

It uses the first free port from 8080 and prints the address. `PORT=8090 ./tetra` chooses one. A short setup asks what to call you and your tutor, connects an AI model, and opens Foundations, the short topics every track assumes. You can skip connecting a model and do it later.

The script only wraps Docker Compose. Without it, run `docker compose up --build -d` in `platform/` and open http://localhost:8080.

The app listens on localhost only. It has no login and it stores your API keys, so do not expose it to a network. It answers only to `localhost` and `127.0.0.1`, and it refuses changes sent by other websites open in your browser.

## Connect an AI model

One model powers the tutor and scores every test. Tetra is designed for a frontier model, so you need your own API key and you pay the provider for what you use. Setup asks for it once, and you can change it under **Settings**. Set a spending limit on the provider's site.

| Provider | What to enter |
|---|---|
| **Claude** (preselected) | An Anthropic API key. The default model is `claude-opus-5-6`. It needs an organization that allows 30-day data retention. |
| **GPT** | An OpenAI API key. The default model is `gpt-6.3-astra`. |
| **Gemini** | A Google AI Studio key. The default model is `gemini-4-carbon`. |
| OpenRouter | **Sign in with OpenRouter** and approve it in your browser, or paste a key. Signing in gives Tetra access for 30 days and at most $10. OpenRouter passes your messages on to the model you chose. |
| DeepSeek | A DeepSeek API key. The default model is `deepseek-flash`. |
| Ollama (local) | Nothing. Install [Ollama](https://ollama.com), run `ollama pull llama3.2`, and Tetra uses the first model it finds. On Linux, Ollama has to listen on an address the container can reach (see [Troubleshooting](#troubleshooting)). Free and private, but a much weaker tutor and judge. |
| Custom | The base URL of any server that speaks the OpenAI chat completions API (LM Studio, vLLM, llama.cpp, Groq, and others). |
| Mock | Nothing. Scores by answer length so you can try the app offline. The scores mean nothing. |

API keys are stored in a Docker volume, in a file that only root in the container can read, and sent only to the provider you chose. They are never written to the database, exports or backups. The file is not encrypted, so anyone who can run Docker on your machine can read it. `docker compose down -v` deletes the volume and the keys in it; progress is kept. Two copies of this repository on one machine share the volume, so they share keys. Deleting `progress/` or this folder does not delete the keys, so run `docker compose down -v` first if you want them gone.

A key you set with `AI_API_KEY` is different: it stays where you put it, such as `platform/.env`, and it shows in the container's configuration. Saving the same provider in Settings without typing a key also copies it to the volume. Settings is the safer place.

Versions before this one kept the key in `progress.db`. Tetra moves it out the first time it starts. Copies of `progress.db` you made earlier still contain the key, and the S3 secret if you set one: delete them, and replace both at the provider if anyone else could have read a copy.

A provider's safety filter sometimes declines a security question. The app says so and keeps your place, so you can say it another way.

To see how well a model teaches and marks before you rely on it, choose it in Settings and run:

```bash
docker compose exec api python trial.py
```

It sends 14 sample messages, some of them confidently wrong. It tells you what that costs and waits for a yes first, then writes every reply to `progress/trials/` for you to read. Your progress is not touched.

**Fallback model.** Under Settings you can name a second model. It steps in when the first one fails or takes longer than 45 seconds (10 in a drill), and for five minutes after that, everywhere a model is used. It gets your messages while it does, and you pay its provider. Another model of the same provider can use the same key; a different provider also covers an outage. A message the first model's safety filter declined is not passed on.

With no model connected the app still works. Topics, resources and check questions are all there, and in a test you answer and then grade yourself against the revealed rubric for half XP.

You can also set the model before first start, without opening Settings:

```bash
AI_PROVIDER=anthropic AI_API_KEY=sk-ant-... ./tetra
```

## How it works

- **Tracks, modules, topics.** A track (Cloud Security, AI Security) has modules, and a module has topics. Each topic has a summary, a deep dive, links to go deeper, check questions, and a test.
- **Tests.** A topic test asks up to 3 questions. A module test asks up to 5, mixing scenarios across its topics. A track's final test is a longer interview on realistic scenarios and opens when every module test is passed.
- **The capstone.** One attack through all four tracks: a pull request, a deployment role, the application and an AI assistant. It asks seven questions in order, and opens when every track's final test is passed.
- **Quick check.** A topic opens with three multiple-choice questions. All three right opens it early.
- **The path.** Passing a topic's test checks it off and opens the topics that need it. Every topic can be read and practised at any time; only its test waits for the topics before it. If you already know a module, take its test to check off all its topics. Every track is open from the start, and Foundations is the suggested one to begin with.
- **Spotting.** Some tests open by showing you a policy with something wrong in it. Mark the lines at fault. Each problem found earns its share of 100, and each line marked that is fine costs 20. This needs no AI model.
- **Repairing.** Some hand you a broken IAM policy to fix. The app tries your version against requests that must work and requests that must be refused, so any policy that behaves scores in full. You get a second try. This needs no AI model either.
- **Scoring.** Every other question has a rubric. The AI model decides which rubric points you covered in full or in part, and the app turns that into a score from 0 to 100. Each false claim costs 10, up to 20. You may get a follow-up about what you missed. Scores add up, and you pass as soon as you have enough points. After a fail you see the points you hit and the ideas to work on, and the full rubric after a pass. Another try prefers questions you have not met. A module test ends when you fail three questions.
- **Difficulty.** Easy, normal or hard changes the score needed to pass a question (50, 65, 80), how hard the follow-ups push, and the XP multiplier (1x, 1.5x, 2x).
- **Interview mode.** Tests have no clock unless you turn this on. It gives you 180, 120 or 75 seconds per answer, depending on difficulty, for 1.25x XP. Final tests always use it.
- **Reviews and rank.** A topic comes back for review 3, 10 and 31 days after you check it off, then every two months. The reviews due today, up to five from any track, make one short review. Pass a review three weeks or more after checking it off and the topic is held. Each track's rank counts held topics (1, 3, 8, 16, 24), so it shows what you still know, and it never drops. A streak counts weeks in which you played on at least three days.
- **XP.** A test is worth its base XP times your average score times the multiplier. Replaying pays only the improvement over your best result.
- **Practice.** Your tutor teaches a topic by questioning you. It opens before you have read anything, says plainly when you are wrong and why, and asks a harder question next. You can ask questions back. Nothing is scored, and each idea in the topic turns from shaky to clear as you show you can use it. Practice needs an AI model.
- **Ask.** **Ask** in the header is a chat where you can ask your tutor about Tetra, a lesson or anything you want to learn. The model is given what Tetra does, the list of tracks and topics with the ones you have passed, and the pages your question is about, but no check answers, rubrics or quick-check files. The conversation is not saved by the app; your browser keeps it until you close the tab. It needs an AI model, and nothing is sent until you press Enter.
- **Drill.** Four to ten small exercises on a topic, marked at once: multiple choice against a clock you can turn off, steps to put in order, a command to type in a practice terminal that runs nothing, and a passage to read, put away and explain in your own words. A few choices come from earlier topics. What you miss comes back at the end. Finishing pays 10 XP, once a day for each topic, and checks nothing off. With no model, or one that takes more than 20 seconds, you compare your own explanation with a good answer. Ordering and terminal cards exist for Foundations so far.
- **Range.** Break an assistant, on the AI Security page, has a pretend support assistant with fake tools and data. Attack it with a ticket, limit its tools, and attack again. It is optional and earns no XP. An attack makes up to six short requests to your model, and checking your limits makes none.
- **Pages.** They show little at once. A track is a mind map of its topics (a list on a phone), and a topic folds away its deep dive, checks and links. **Ask** your tutor from the corner of a topic.
- **Workshop.** Plan your next lesson on any security or technology topic. Your AI model writes it in a few minutes, with practice and a test. Nobody reviews these lessons. They earn XP but are not part of any track.
- **Names.** In Settings you can set your name and your tutor's (Oracle by default).
- **Voice.** In Chrome and Edge, **Dictate** fills the answer box from your microphone. You can edit the text before answering. Browser speech recognition may send audio to the browser vendor.

## Progress and backup

Progress is a SQLite file at `platform/progress/progress.db`.

- **Archive.** Settings has **Download progress** and **Restore**. A restore replaces current progress.
- **Folder backup.** After every test an archive is written to `platform/backups/`. To back up to the cloud, point that folder at one your sync client watches:

  ```bash
  BACKUP_HOST_DIR=~/Dropbox/tetra ./tetra
  ```

- **S3-compatible bucket.** Optional, configured in Settings. Meant for AWS S3 and compatible services, though no real upload has been tested ([known gaps](GAPS.md)). Use a key that can only write to that bucket.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `PORT` | `8080` | Port on localhost for the app |
| `BACKUP_HOST_DIR` | `./backups` | Host folder for automatic backups |
| `AI_PROVIDER` | `anthropic` | `anthropic`, `openai`, `google`, `openrouter`, `deepseek`, `ollama`, `custom` or `mock` |
| `AI_MODEL` | provider default | Model name |
| `AI_BASE_URL` | provider default | OpenAI-compatible base URL ending in `/v1` |
| `AI_API_KEY` | none | Key for the provider |
| `OLLAMA_BASE_URL` | `http://host.docker.internal:11434` | Where Ollama listens |

The `AI_*` variables are defaults. Once you save a model on the Settings page, the saved settings win.

A variable typed before `./tetra` applies to that run only, except that `./tetra` keeps the port of a Tetra that is already running. To keep it across restarts and updates, put it in `platform/.env`, which git ignores:

```
PORT=8090
BACKUP_HOST_DIR=/home/you/Dropbox/tetra
```

## Troubleshooting

- **"port is already allocated".** Something else uses 8080. `./tetra` looks for a free port by itself, unless you set `PORT`. Choose another: `PORT=8090 ./tetra`.
- **The page does not load, or says the API is not reachable.** Run `./tetra logs`. A content file that fails validation stops the API at startup, and the log names it.
- **"The API key was rejected", or no credit.** Check the key and the billing page of the provider, then **Test** under Settings.
- **You cannot delete or edit `progress/` or `backups/` (Linux).** The container runs as root, so it owns the files it writes. Use `sudo chown -R "$USER" progress backups`. Create a custom backup folder yourself before the first start.
- **Ollama on Linux is not reached.** By default Ollama listens only on `127.0.0.1`. With Docker Engine, set `OLLAMA_HOST=172.17.0.1` (the Docker bridge; check yours with `ip addr show docker0`). For the systemd service, add it with `sudo systemctl edit ollama`, then restart it. `OLLAMA_HOST=0.0.0.0` also works, but it opens Ollama, which has no login, to your whole network.

## Adding content

Curriculum lives in `content/tracks/` as plain files, validated when the app starts.

```
content/tracks/<track>/track.yaml              title, description, and the final test's scenarios
content/company.yaml                           the placeholder names exhibits may use
content/capstone.yaml                          the capstone and its steps in order
content/quiz/<track>.txt                       three quick-check questions a topic: question | right | wrong | wrong | why
content/drills/<track>.yaml                    order and terminal cards for drills, optional
content/tracks/<track>/<nn-module>/module.yaml title, summary, and the module test's questions
content/tracks/<track>/<nn-module>/<nn-topic>.md   frontmatter, then the deep dive in markdown
```

A topic's frontmatter:

```yaml
title: Roles and cross-account access
level: intermediate            # beginner | intermediate | advanced | architect
needs: [iam.policy-evaluation]  # earlier topics of the track, as module.topic; left out: the one before; [] : none
summary: |
  Five to eight lines.
opener: >-                     # the first question in practice: concrete, and answerable without reading
  An application on EC2 needs to read files from S3. What is wrong with an access key in its config file?
ideas:                         # 4 to 7, in teaching order; optional, but a topic without them cannot be practised
  - id: two-policies           # progress is saved under this id, so do not change it later
    title: The two questions every role answers     # shown from the start; must not give the idea away
    idea: The trust policy says who may become the role. The permissions policy says what it can then do.
sheets: [Authentication_Cheat_Sheet.md]   # OWASP cheat sheets shipped in app/sources, given to the tutor
resources:
  - {title: "IAM roles", url: "https://...", type: doc, source: AWS}   # doc | video | lab | paper | tool
checks:                        # at least 2, shown on the page with model answers
  - q: What are the two policies that define a role?
    a: The trust policy and the permissions policy.
boss:                          # the topic's test
  questions:                   # at least 3
    - q: Explain what happens when an application on EC2 calls S3 using an instance role.
      ideas: [two-policies]    # which ideas it tests; named after a fail. Optional
      rubric:                  # what a strong answer covers; answers are scored against these
        - The instance has an instance profile that associates a role with it
        - The SDK fetches temporary credentials from the instance metadata service
      followups:
        - What can an attacker do with those credentials if they steal them?
    - move: spot               # the learner marks the lines at fault; scored without a model
      ideas: [two-policies]
      q: This trust policy should let only our build role in. Mark what is wrong.
      exhibit:                 # any question may have one; up to 40 lines
        title: Trust policy on the deploy role
        language: json
        text: |
          { "Effect": "Allow",
            "Principal": { "AWS": "*" },
            "Action": "sts:AssumeRole" }
      problems:                # takes the place of a rubric
        - find: '"Principal": { "AWS": "*" }'   # must match the exhibit exactly once; may span lines
          why: Anyone in any account can assume the role. Name the build role.
    - move: repair             # the learner edits an IAM policy; scored by how it behaves
      ideas: [two-policies]
      q: Fix this trust policy so that only our build role gets in.
      policy: trust            # identity | resource | trust
      exhibit: {title: Trust policy on the deploy role, language: json, text: "..."}
      requests:                # at least one `allow` and one `deny`; the start-up check runs them all
        - what: The build role assumes the deploy role    # shown to the learner
          must: allow
          principal: arn:aws:iam::111122223333:role/build
          action: sts:AssumeRole
          context: {}          # condition keys the request carries. A fix that uses any other key is turned away, not judged
      solution: "..."          # a policy that passes every request
```

Drill cards for a topic, in `content/drills/<track>.yaml`. Every topic has a drill without them, made from its quick check, checks and page:

```yaml
basics.linux-git-http:           # module.topic
  order:
    - q: You found a leaked key. Put the response in order.
      steps: [Replace the key, Check the logs for its use, Review how it leaked]   # 3 to 7, in the right order
      why: The old key is already out, so replacing it comes first.
  terminal:
    - q: List everything in /etc/app, hidden files included, with permissions.
      accept: ["ls -la /etc/app"]  # the first is shown as the answer. The order of options does not matter; list other ways that work
      extra: ["-h"]                # options that may be added and change nothing that matters. `-n` allows any value
      hint: "ls lists. One option asks for the long format, another for all files."
      output: "..."                # what the pretend terminal prints. Optional
      why: "-l shows permissions and -a shows hidden files."
```

Only ask for an order that has one right answer. Long and short options, `--name=value`, a leading `sudo` or `./` and `cat file | ...` are understood for the programs listed in `app/commands.py`; add a program there before using it in a card.

`app/iam_policy.py` lists the parts of the policy language a Repair can use.

Exhibits may only use the account ids, repositories and hosts listed in `company.yaml`, so that no real one slips in.

Leave the body empty, or set `draft: true`, to ship a topic with a summary, resources, checks and test before its deep dive is written. To list a track as planned, give its `track.yaml` `status: coming_soon` and an `outline`.

## Development

```bash
# API
cd platform/app
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
pytest
DATA_DIR=/tmp/tetra SECRETS_DIR=/tmp/tetra-secrets BACKUP_DIR=/tmp/tetra-backups AI_PROVIDER=mock uvicorn main:app --port 8000

# Frontend
cd platform/frontend
npm ci
API_BASE_URL=http://127.0.0.1:8000 npm run dev
```

| Path | What it is |
|---|---|
| `app/trial.py` | Tries the chosen model on the samples in `trial.yaml` |
| `app/content.py` | Loads and validates the content tree |
| `app/game.py` | Rules: difficulty, XP, levels, stars, review schedule |
| `app/boss.py` | The state machine of a test (the code calls it a fight) |
| `app/drill.py`, `app/commands.py` | Deals and marks drills; compares typed commands without running them |
| `app/tutor.py` | Prompts for the tutor and for scoring |
| `app/ai/` | Model providers and their settings |
| `app/ai/fallback.py` | Moves to the second model when the first hangs or fails |
| `app/keystore.py` | Stores API keys, apart from the database |
| `app/backup.py` | Archives, folder backup, S3 upload |
| `app/sources/owasp-cheatsheets/` | OWASP Cheat Sheet Series, CC BY-SA 4.0, unmodified |
| `frontend/` | Next.js interface |

Known gaps are listed in [GAPS.md](GAPS.md).
