# Contributing

Corrections to the curriculum matter most: it was written by an AI model and has not been reviewed by a subject expert.

## Content

A topic is one Markdown file in `platform/content/tracks/`. Its quick check is in `platform/content/quiz/`. The [platform guide](platform/README.md#adding-content) describes both formats.

- Say in the pull request which source you checked the change against.
- Do not change the `id` of an idea, or rename a topic's file: progress is saved under them.
- Do not paste text you have no right to license.

## Code

See [Development](platform/README.md#development). Run `pytest` in `platform/app`, and `npm run build` in `platform/frontend` if you changed the interface. [GLOSSARY.md](GLOSSARY.md) defines the words used in code and content.

## Licence

By contributing you agree that your code is licensed under [Apache 2.0](LICENSE) and your curriculum changes under [CC BY 4.0](platform/content/LICENSE). Never commit API keys or anything from `platform/progress/`.
