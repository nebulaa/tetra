---
title: Secrets in code
level: beginner
needs: [data-protection.cryptography-in-practice]
summary: |
  Passwords, API keys and private keys end up in source code because it is easy. From there they spread to every copy, and removing the line does not
  remove the history. Treat a committed secret as leaked, and replace it first. Then keep secrets in a store made for them, give each application its own,
  prefer credentials that expire, and let a scanner stop the next one before it is pushed.
sheets: [Secrets_Management_Cheat_Sheet.md]
resources:
  - {title: "About secret scanning", url: "https://docs.github.com/en/code-security/secret-scanning/introduction/about-secret-scanning", type: doc, source: GitHub}
  - {title: "Gitleaks", url: "https://github.com/gitleaks/gitleaks", type: tool, source: Gitleaks}
  - {title: "Remediating a leaked secret in your repository", url: "https://docs.github.com/en/code-security/secret-scanning/working-with-secret-scanning-and-push-protection/remediating-a-leaked-secret", type: doc, source: GitHub}
opener: >-
  You notice that you pushed a password to a shared repository ten minutes ago. You delete the line and push again. Is the problem solved?
ideas:
  - id: git-remembers
    title: Why deleting is not enough
    idea: >-
      Every version stays in the history, and every clone, fork, build and backup has a copy. In a public repository, programs find new secrets within
      minutes.
  - id: replace-first
    title: The first thing to do
    idea: >-
      Make the secret worthless. Create a new one, switch over, cancel the old one. Then look at whether someone used it. Cleaning the history comes last
      and is optional.
  - id: secrets-live-elsewhere
    title: Where secrets belong
    idea: >-
      In a store made for them, which controls who reads what, keeps a record and helps with replacing. The code contains only the name of the secret.
  - id: best-secret-is-none
    title: Better than a safe secret
    idea: >-
      None at all, or one that expires in minutes. A machine can prove who it is through its platform and receive short-lived credentials.
  - id: stop-it-at-the-door
    title: Catching the next one
    idea: >-
      A scanner that refuses the push is worth more than one that reports a day later. Scan the history once, and the build output and images too.
  - id: easy-to-replace
    title: What to practise
    idea: >-
      Replacing. If a change of key takes a week and scares everyone, nobody will do it when it counts. Give each application its own, so that only one has to
      change.
checks:
  - q: Is an environment variable a safe place for a secret?
    a: It is better than code, but every process and crash report of that application can show it. The real question is where the value comes from and who can read it there.
  - q: Which secrets may be in the code of a web page?
    a: None. Everything sent to the browser is public, minified code included. Some keys are made to be public and are limited in what they can do.
boss:
  questions:
    - ideas: [git-remembers, replace-first]
      q: >-
        A cloud access key was pushed to a public repository an hour ago. List your steps in order and explain why cleaning the repository is not the first.
      rubric:
        - Deactivate the key at once, since others have very likely found it already
        - Look at what was done with it since the push, in all regions, and for anything left behind
        - Give the application a new credential, better one that expires
        - Rewriting history does not take back copies, so it comes later if at all
      followups:
        - The key belongs to a system that breaks without it, at noon on a working day. Do you still deactivate it?
    - ideas: [secrets-live-elsewhere, easy-to-replace]
      q: >-
        Ten applications use the same database password, which is in ten settings files. Describe the way to a better state in steps that do not break anything.
      rubric:
        - Give each application its own user with only its own rights, one at a time
        - Put the passwords into a secrets store and let the applications read them at start or regularly
        - When all have changed, cancel the shared password and see who complains
        - Automate the regular change, with two valid users or passwords for the time in between
      followups:
        - How does an application prove to the store that it may read the secret?
    - ideas: [best-secret-is-none]
      q: >-
        A build job uploads files to a cloud account with a key stored in the build system. Suggest a design without any stored key, and explain how trust is
        established.
      rubric:
        - The build system gives each run a signed identity token
        - The cloud account trusts that issuer and checks which repository and branch it comes from
        - It hands out credentials that last for minutes and allow only the upload
        - Nothing remains that could be stolen and used later
      followups:
        - What goes wrong if the check of the repository is too loose?
    - ideas: [stop-it-at-the-door]
      q: >-
        You switch on secret scanning, and it reports 1,300 findings in old repositories. How do you deal with them without giving up?
      rubric:
        - Find out which still work, since only those are an emergency
        - Begin with those that are powerful or were public
        - Block new ones at the push from today, so that the number cannot grow
        - Group the rest by owner and system, and mark test values and false alarms with a reason
      followups:
        - How do you check whether a secret still works without doing harm?
    - move: spot
      ideas: [secrets-live-elsewhere, git-remembers, best-secret-is-none]
      q: >-
        Mark the lines through which a secret gets somewhere it should not be.
      exhibit:
        title: Dockerfile for the Bookings web app
        language: dockerfile
        text: |
          FROM node:24-slim AS build
          WORKDIR /app
          ARG NPM_TOKEN
          COPY package.json package-lock.json ./
          RUN echo "//registry.npmjs.org/:_authToken=${NPM_TOKEN}" > .npmrc && npm ci
          COPY . .
          ENV NEXT_PUBLIC_API=https://api.acme.example
          ENV NEXT_PUBLIC_PAYMENT_KEY=sk_live_REDACTED
          RUN npm run build

          FROM node:24-slim
          WORKDIR /app
          COPY --from=build /app/dist ./dist
          USER node
          CMD ["node", "dist/server.js"]
      problems:
        - find: 'ARG NPM_TOKEN'
          why: >-
            Build arguments are recorded in the history of the build stage. Anyone with that stage or its cache can read the token. Use a secret mount, which
            leaves nothing behind.
        - find: 'ENV NEXT_PUBLIC_PAYMENT_KEY=sk_live_REDACTED'
          why: >-
            NEXT_PUBLIC_ means that the value goes into the code every visitor downloads. A secret payment key would be public. It is also in the repository.
    - ideas: [easy-to-replace, replace-first, best-secret-is-none]
      q: >-
        Someone suggests changing all secrets automatically every 30 days. Discuss what that gains, what can go wrong, and where you would put the effort first.
      rubric:
        - It limits how long an unnoticed stolen secret works, and keeps replacing in practice
        - A thief needs minutes, so it does not replace noticing and reacting
        - Badly automated, it breaks applications that read the secret only at start
        - Replacing long-lived secrets by short-lived ones gains more than changing them often
      followups:
        - Which secret in your company would you be most afraid to change?
---

## Ten minutes ago

You pushed a password by accident. You delete the line and push again. The file looks clean.

`git log -p` shows it to everybody. Git keeps every version, which is what it is for. And since your push there may be copies in colleagues' clones, in forks, in the build system's cache and in a backup. If the repository is public, programs that watch for new secrets have found it already. That takes minutes, not days.

So the rule is simple: **a secret that was committed is leaked.** Act as if someone has it.

## What to do, in order

1. **Replace it.** Create a new one, switch over, cancel the old one. If it is dangerous and not needed this minute, cancel first.
2. **Look.** Was it used, by whom, since when? What could it open? Did they leave anything behind?
3. **Fix the way** it got in.
4. **Clean the history** if you like. It is tidier, it disturbs everybody's clones, and it protects nothing by itself.

Many people start with step 4 and stop there.

## Where they hide

- settings files, and their friends `.bak`, `.old` and `.env.example`
- tests ("only a test account", on the real system)
- comments, tickets and chat
- build logs, and layers of container images
- **code sent to the browser.** Everything there is public. In many frameworks a prefix such as `NEXT_PUBLIC_` or `VITE_` means "put this into the page"
- notebooks, with the output of the cell still there

## Where they belong

In a **secrets store**: AWS Secrets Manager, HashiCorp Vault, or your platform's own. The code holds only a name:

```python
password = secrets.get("bookings/database")
```

The store decides who reads what, records it, and helps with replacing. For one machine, a file outside the repository with narrow rights is a start.

An **environment variable** is a way to hand a secret to a program and not a place to keep it. Ask where the value came from before that. And remember that a crash report may print all of them.

## Better: no secret

The best secret is one that does not exist.

- A server on AWS uses a **role**, and gets credentials that expire by themselves.
- A build on GitHub shows a signed identity token, and the cloud gives it credentials for a few minutes.
- People sign in with single sign-on instead of sharing a password.

The question then moves to "who may take this role?", which you can see, review and change without a panic.

## Catching the next one

People will do it again. Put the check where it is cheapest:

1. **Before the push.** GitHub's push protection, or `gitleaks` in a hook, refuses it. Nothing has leaked yet.
2. **In the pipeline.** Catches those who skipped the hook.
3. **Over the whole history**, once. Expect a long list, and sort by "does it still work?"

A scanner knows typical patterns, such as `AKIA…`. It does not recognise `password = "summer"` with certainty. Reviewers still have eyes.

## Practise replacing

The best sign of health is how long a replacement takes. If it takes a week, five teams and a prayer, nobody will do it on suspicion alone.

- One secret for each application, never shared. Then a change affects one.
- Allow two to be valid at once, so that there is no gap.
- Let applications read the secret again now and then, and not only at start.
- Do it on a quiet day, before you must.

## In a review

1. Which long-lived secrets are left, and who could replace each one?
2. What would someone find in the history of our oldest repository?
3. Which values are in the code sent to the browser?
4. How long did the last replacement take?
