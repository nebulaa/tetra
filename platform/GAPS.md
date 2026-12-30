# Known gaps

State of `platform/`. Updated 2026-12-26.

## Verified

- **Tests.** 484 pass (`pytest` in `app/`). They cover the rules, tests, practice, the Workshop, the path, the capstone, the content files, providers, backup, Ask, drills and the API. Every page was opened on 2026-12-26 in a headless browser (desktop dark, and a phone-width light sample) with the mock model: no script errors and no sideways scrolling.
- **A fresh install.** On 2026-12-23, a clean copy of `main` was built with `docker compose up --build` and played by a script in a browser with the mock model: setup, practice, all of Foundations (then three topics) and its tests, and the first topic test of each other track. Progress was still there after a restart, and the export worked.
- **First run with no model.** On 2026-12-26, a fresh build of the working tree on Linux (WSL with Docker Desktop) went through setup with **Skip for now** in a headless browser, and opened the home, Settings, Workshop, Range, a track and a practice page at phone width with no console errors.
- **Cheat sheets.** The 137 sheets and their licence file match upstream commit `29994dd` byte for byte (2026-12-26).
- **The interface.** `npm run build` passes. The capstone was played from closed to a fail in a browser, before its text was shortened. Its pass is only tested in the API.
- **Links.** Of 298 different links in the topic files, 293 answered on 2026-12-26. The other five (four at CISA, one at RAND) refuse automated requests. That a link answers does not show the page still says what the topic says.

## Not verified

- **Real models.** How well a model teaches, scores and writes Workshop lessons has not been measured. `trial.py` is there to find out, and it needs a key and costs money.
- **Ask.** Not tried with a real model, so how well it stays on the lessons, and whether it holds back test answers, is unknown. The rule against handing over answers is only an instruction to the model.
- **OpenRouter sign-in.** Tested up to the point where an account is needed.
- **The default models** at OpenAI, Google and DeepSeek were taken from their documentation and never called.
- **S3 upload.** Only the "no bucket set" path is tested. The upload asks for server-side encryption (`AES256`), which some S3-compatible servers may refuse.
- **Ollama.** Not run against a real Ollama, on Linux or elsewhere.
- **macOS and Windows.** The install has not been tried on either without WSL.
- **Dictation.** Not tried in a browser with a microphone.
- **Drills.** Marking an explanation has only been tried with the mock model. Dragging steps was tried with a mouse in Chromium; on a touch screen, use the arrow buttons.
- **Screen readers.** Not tried with a real one.

## Content

| Track | Topics with a full page, practice and a test |
|---|---|
| Foundations | 8 |
| Application Security | 24 |
| Cloud Security | 24 |
| DevSecOps | 24 |
| AI Security | 24 |

- The quick-check questions, their reasons and the topic prerequisites were also written by an AI model and have not been reviewed.
- Curriculum was written by an AI model and has not been reviewed by a subject expert. Some facts were checked against official pages. The rest is general knowledge.
- The ordering and terminal cards of the drills were written by an AI model. Commands were checked against documentation or run locally where the tool was installed, but no person has reviewed them. Sample outputs are made up.
- The capstone asks the same seven questions each time.
- Few video resources. Only three are linked, each confirmed to exist.
- Cloud Security covers AWS only. GCP and Azure are not started.

## Product

| Gap | Note |
|---|---|
| No hands-on labs in the app | Labs appear only as external resource links. There is no Lab Runner and none is planned. |
| Old names in the code | The code and the content files still say `boss`, `fight` and `spar`. The interface says test and practice. |
| One learner per install | No profiles or accounts. |
| Containers run as root | On Linux the files in `progress/` and `backups/` are owned by root. |
| No database migrations | A new table appears on update, but a changed column would need a migration that does not exist yet. |
| Tests are not resumable from the home page | Reloading the test page resumes it, but nothing links back to an unfinished test. |
| No ESLint configuration | `next lint` prompts for setup. |
