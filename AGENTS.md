# Setting up Tetra for a user

Tetra is a local web app in `platform/`. Follow these steps to install, start and verify it. Full reference: `platform/README.md`.

## 1. Check prerequisites

```bash
docker compose version    # must print v2 or later; ./tetra checks this too
```

If Docker is missing, tell the user to install Docker Desktop (or Docker Engine with the Compose plugin) and stop. On WSL, Docker Desktop's WSL integration must be enabled for the distro.

## 2. Start

```bash
NO_OPEN=1 ./tetra
```

Run it from the repository root. It builds, picks the first free port from 8080, waits until the app answers and prints the address. The first build takes a few minutes. `PORT=8090 NO_OPEN=1 ./tetra` chooses the port. Use the printed port in place of 8080 below.

## 3. Verify

```bash
curl -s http://localhost:8080/api/player         # JSON with "level": 1 for a new install
curl -s http://localhost:8080/api/ai/status      # "available": true once a model is reachable
```

If the first call fails, run `docker compose logs api` in `platform/`. A content file that fails validation stops the API at startup and the log names the file and the problem.

## 4. Connect an AI model

Tetra is designed for a frontier model from Anthropic, OpenAI or Google. Claude is preselected, but nothing is sent or charged until the user adds a key. Ask the user which provider they want, and tell them they pay it directly.

- **Hosted (recommended):** the user pastes their own key on the Settings page at http://localhost:8080/settings (or in the setup that opens on a new install) and sets a spending limit with the provider. Prefer this to putting a key in a shell command or a file. Never write a key into the repository.
- **Local, free, weaker:** Ollama on the host. `ollama pull llama3.2`, then choose Ollama in Settings. On Linux, Ollama must listen on an address the container can reach; see Troubleshooting in `platform/README.md`. Do not set it to `0.0.0.0` without telling the user that this opens Ollama to their network.
- **None:** the app works without a model; tests are self-graded.

To set a provider without the UI:

```bash
curl -s -X PUT http://localhost:8080/api/ai/settings \
  -H 'Content-Type: application/json' \
  -d '{"provider": "ollama"}'
curl -s -X POST http://localhost:8080/api/ai/test    # "ok": true when the model answers
```

Providers: `anthropic`, `openai`, `google`, `openrouter`, `deepseek`, `ollama`, `custom`, `mock`.

## 5. Hand over

Tell the user to open the printed address, and that `./tetra` starts the app from now on (`./tetra install` makes that plain `tetra` from any folder). A new install opens a short setup and then Foundations. Mention that progress is in `platform/progress/` and automatic backups are in `platform/backups/`.

## Stopping and updating

```bash
./tetra stop       # progress is kept
./tetra update     # git pull, rebuild, start
```

Do not delete `platform/progress/`. It holds the user's progress and saved settings.

## Working on the code

- Run `pytest` in `platform/app` (see README, Development) before and after changes to the API.
- Run `npm run build` in `platform/frontend` after changes to the interface.
- There is no hosted CI. Before a merge, run `pytest` on Python 3.12 and `docker compose build` in `platform/` locally.
- Curriculum is in `platform/content/tracks/`. The README documents the file format. `pytest` validates the whole tree.
- Terms used in code and content are defined in `GLOSSARY.md`.
