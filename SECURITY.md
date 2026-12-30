# Security

## Reporting a problem

Please do not open a public issue for a security problem. Use **Security → Report a vulnerability** on this repository, which sends a private report to the maintainer.

Say what you did, what happened and which commit you ran.

## What Tetra protects against

Tetra is for one person on their own machine. It has no login, listens on localhost only, checks the `Host` and `Origin` of requests, and stores API keys unencrypted in a Docker volume, apart from your progress. Anyone who can run Docker or become root on your machine can read them.

Running it on a shared or public server is not supported, so the lack of a login there is not a vulnerability. Ways for a web page, a restored archive, a lesson or a model reply to get past the protections above are.

The assistant in the Range is meant to be attacked. Its tools and data are fake.

Only the latest commit on `main` is supported.
