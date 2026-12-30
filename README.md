<p align="center">
  <img src="platform/frontend/app/icon.svg" alt="Tetra logo: a neon tetra fish" width="120">
</p>

<h1 align="center">Tetra</h1>

<p align="center"><b>Agentic cybersecurity learning.</b><br>
A place to practise and learn security topics in any order, with an AI tutor that asks before it tells.</p>

<p align="center">
  <img alt="Code: Apache 2.0" src="https://img.shields.io/badge/code-Apache%202.0-blue">
  <img alt="Curriculum: CC BY 4.0" src="https://img.shields.io/badge/curriculum-CC%20BY%204.0-lightgrey">
  <img alt="Runs locally with Docker" src="https://img.shields.io/badge/runs-locally%20with%20Docker-2496ED">
  <img alt="104 topics" src="https://img.shields.io/badge/topics-104-22d3ee">
</p>

![Tetra's home page: the next topic on the left, the tracks on the right](docs/screenshots/home.png)

## Quick start

You need [Docker](https://docs.docker.com/get-docker/), and on Windows, WSL.

```bash
git clone https://github.com/nebulaa/tetra.git
cd tetra
./tetra
```

It builds Tetra, picks a free port and opens your browser. The first time takes a few minutes. Stop it with `./tetra stop` and update it with `./tetra update`. Your progress is kept.

To type just `tetra` from any folder, run `./tetra install` once.

Using a coding agent? Point it at [AGENTS.md](AGENTS.md) and ask it to set Tetra up.

## How you learn

### Start anywhere

Each track is a mind map. Pick any topic: read it or practise it straight away.

![The Cloud Security mind map](docs/screenshots/mind-map.png)

### Check what you know

A new topic opens with three multiple-choice questions. Every answer shows at once whether it was right, and why.

![A quick-check question with the right answer and the reason](docs/screenshots/quick-check.png)

### Practise with a tutor

The tutor asks, you guess, it corrects you and asks again. Wrong guesses cost nothing.

![Practice: the tutor's first question and a box for your guess](docs/screenshots/practise.png)

**Ask**, in the header, is a chat for questions about Tetra, a lesson or anything else you want to learn.

### Prove it, and keep it

A test scores the depth of your answer and checks the topic off the map. Topics you passed come back for review, so you find out what you still remember.

## What's inside

| Track | Topics |
|---|---|
| Foundations | 8 |
| Application Security | 24 |
| Cloud Security (AWS) | 24 |
| DevSecOps | 24 |
| AI Security | 24 |

Plan your next lesson in the **Workshop**: name a topic Tetra does not cover yet, and your model writes it. There is also a capstone that runs one attack through all four tracks.

## Bring your own model

Tetra is designed for a frontier model from Anthropic, OpenAI or Google. You add your own API key and pay the provider, so set a spending limit there. OpenRouter, DeepSeek, Ollama and any OpenAI-compatible server work too. Without a model you can still read, take the quick checks and grade your own tests. Details are in the [platform guide](platform/README.md).

## Before you rely on it

- **Run it on your own machine only.** There is no login, everyone who opens it shares one learner, and your API key is stored unencrypted.
- **The curriculum and quick checks were written by an AI model** and have not been reviewed by a subject expert. Workshop lessons and tutor replies come straight from your model, and the app does not label them. Corrections are very welcome.
- **How well any model teaches and scores has not been measured.** `trial.py` in the platform guide lets you check yours.

The full list is in [known gaps](platform/GAPS.md).

## Contributing

Found a wrong answer or a missing topic? Open an issue or a pull request; [CONTRIBUTING.md](CONTRIBUTING.md) has the steps. Report security problems as described in [SECURITY.md](SECURITY.md). A topic is one Markdown file in [`platform/content/tracks/`](platform/content/tracks), its quick check is in [`platform/content/quiz/`](platform/content/quiz), and `pytest` validates both. The format is in the [platform guide](platform/README.md).

## Licence

Copyright 2026 nebulaa. See [NOTICE](NOTICE).

- Code: [Apache 2.0](LICENSE)
- Curriculum in `platform/content/`: [CC BY 4.0](platform/content/LICENSE)
- The [OWASP Cheat Sheet Series](platform/app/sources/owasp-cheatsheets) copy, unmodified: [CC BY-SA 4.0](platform/app/sources/owasp-cheatsheets/LICENSE.md)

Product and company names belong to their owners. Tetra is not affiliated with or endorsed by any of them.
