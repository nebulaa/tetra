---
title: Secrets in pipelines
level: beginner
needs: [pipeline-as-target.threat-modeling-ci-cd]
summary: |
  Pipelines need credentials, and each credential can leak through logs, artifacts, caches, or code that runs beside it. Masking in the log helps against accidents and does not stop
  anyone who wants the value. Reduce the number of secrets first, give each to the one step that needs it, and know how you would replace it within an hour.
sheets: [Secrets_Management_Cheat_Sheet.md, GitHub_Actions_Security_Cheat_Sheet.md]
resources:
  - {title: "Secrets in GitHub Actions", url: "https://docs.github.com/en/actions/concepts/security/secrets", type: doc, source: GitHub}
  - {title: "About push protection", url: "https://docs.github.com/en/code-security/concepts/secret-security/about-push-protection", type: doc, source: GitHub}
  - {title: "Gitleaks, finds secrets in repositories", url: "https://github.com/gitleaks/gitleaks", type: tool, source: Gitleaks}
opener: >-
  Your build platform replaces every secret in the log with three stars. A colleague concludes that nobody can read the secrets. How would you print one anyway?
ideas:
  - id: who-can-read
    title: Who can read a pipeline's secret
    idea: >-
      Everybody who can change what the job runs, and every program that runs in it. On GitHub, write access to a repository is enough to use its repository secrets.
  - id: masking-is-for-accidents
    title: What the stars in the log do
    idea: >-
      They hide the exact value. Turn it round, encode it or cut it in two, and it is printed in full. That stops accidents and nobody else.
  - id: ways-out
    title: How secrets get out
    idea: >-
      Logs, artifacts, container images, caches, debug output, and simply a connection to the outside from any program in the job.
  - id: fewest-steps
    title: Where a secret should be visible
    idea: >-
      In the one step that needs it, in a job that only runs reviewed code. Not at the top of the workflow, where every package's install script can see it.
  - id: replace-first
    title: When one has leaked
    idea: >-
      Replace it, then clean up. Deleting the log or the commit does not help, since somebody may have a copy. After that, look for how it was used.
  - id: fewer-is-best
    title: The best protection for a secret
    idea: >-
      Not to have it. Many can be replaced by a short-lived credential, or read by the running service itself, without the pipeline ever seeing them.
checks:
  - q: Why is masking no protection against an attacker?
    a: It hides only the exact value. Any transformation, such as base64, passes through, and a program can also send the value somewhere without printing it.
  - q: A secret was committed and removed a minute later. Is it safe?
    a: No. It stays in the history, and automatic searchers watch public repositories all the time. Replace it.
boss:
  questions:
    - ideas: [who-can-read, masking-is-for-accidents]
      q: >-
        An engineer says "Secrets in our build system are safe. Nobody can see them in the settings, and logs show stars." Correct this politely and completely.
      rubric:
        - Not showing them in the settings only means that they cannot be read there
        - Whoever can change the workflow, or a script it calls, can use and print the value
        - Every package and action in the job can read what the job can read
        - Stars cover the exact value only, so an encoded one passes
      followups:
        - So what is a secret in the build system protected against?
    - ideas: [replace-first, ways-out]
      q: >-
        A colleague calls. The database password was visible in a build log for three days, and they have just deleted the log. What do you say, and what happens next?
      rubric:
        - Thanks them for calling, and says that the password must be replaced now whatever happened to the log
        - Finds out who could read the log, for example everybody if the repository is public
        - Checks the database's records for unusual use since the first of those days
        - Finds out how it got into the log and prevents that
      followups:
        - Replacing the password will break three services. How do you go about it?
    - ideas: [fewest-steps, ways-out]
      q: >-
        A deployment key is defined for the whole workflow, because "then we only have to write it once". Which programs can read it, and how would you rearrange it?
      rubric:
        - All steps of all jobs, including packages' install scripts, tests and outside actions
        - Gives it only to the step that deploys
        - Puts that step in a job of its own that does not install or test anything
        - Uses a protected environment, so that it is only released for the right branch and after approval
      followups:
        - How does the deployment job get the finished build?
    - ideas: [fewer-is-best]
      q: >-
        A pipeline has these secrets: a cloud key, a password for the production database, a token for publishing packages and a webhook address for chat messages. Which can you get rid of,
        and how?
      rubric:
        - The cloud key, by letting the pipeline take a role for a short time
        - The database password, since the running service can fetch it itself, unless the pipeline changes the database
        - The publishing token, where the registry accepts the build platform's identity
        - The webhook address may stay, as the least harmful, and says what someone could do with it
      followups:
        - The pipeline does have to change the database's tables. What now?
    - move: spot
      ideas: [ways-out, fewest-steps, masking-is-for-accidents]
      q: >-
        This job builds a container image and is meant to be careful with secrets. Mark the lines through which one gets out, or is given to more than need it.
      exhibit:
        title: Build job, acme/bookings
        language: yaml
        text: |
          build:
            runs-on: ubuntu-latest
            permissions:
              contents: read
              packages: write
            env:
              DB_PASSWORD: ${{ secrets.DB_PASSWORD }}
            steps:
              - uses: actions/checkout@v6
                with:
                  persist-credentials: false
              - run: npm ci
              - run: docker build --build-arg NPM_TOKEN=${{ secrets.NPM_TOKEN }} -t app .
              - name: Check that the password is set
                run: echo "$DB_PASSWORD" | base64
              - run: ./scripts/push-image.sh app
                env:
                  REGISTRY_TOKEN: ${{ secrets.GITHUB_TOKEN }}
      problems:
        - find: 'DB_PASSWORD: ${{ secrets.DB_PASSWORD }}'
          why: >-
            Every step can read it, and so can every install script that `npm ci` runs. Building an image does not need a database password at all.
        - find: 'docker build --build-arg NPM_TOKEN=${{ secrets.NPM_TOKEN }} -t app .'
          why: >-
            Build arguments are kept in the image's history. Everyone who can pull the image can read the token. Use a build secret instead.
        - find: 'run: echo "$DB_PASSWORD" | base64'
          why: >-
            The log hides the password and prints its encoded form, which anyone can turn back.
    - ideas: [fewer-is-best, replace-first, who-can-read]
      q: >-
        You take over a build system with sixty secrets, and nobody knows what most of them are for. What is your plan for the first month?
      rubric:
        - Makes a list with purpose, owner, rights, age and last use, starting with those that reach production
        - Looks in the logs of the target systems to see which are still used
        - Switches unused ones off before deleting them, so that a mistake can be undone
        - Replaces old and powerful ones, and moves to short-lived credentials where possible
        - Agrees that new ones need an owner and an expiry date
      followups:
        - You switch one off, and something breaks at night. Was that a failure?
---

## Who can read it?

A build platform stores secrets encrypted and never shows them again. That sounds safe. But the job needs the real value, so it gets it. And everything in the job gets it too:

- your own scripts, **which every engineer can change**,
- each package that runs an install script,
- each action from the marketplace,
- the test that somebody wrote this morning.

GitHub says it directly: whoever has **write access** to a repository can read the repository's secrets. They only have to write a workflow that does it.

## The three stars

```
Logging in with password ***
```

This is **masking**. The platform looks for the exact value and hides it. Now try this:

```bash
echo "$PASSWORD" | rev       # backwards
echo "$PASSWORD" | base64    # encoded
```

Neither is the exact value, so both are printed. Masking saves you from accidents. It does not stop anyone who wants the secret, and such a person does not need the log anyway. They can send it to their own server.

## The ways out

| Way | How it happens |
|---|---|
| **Log** | Debug output, an error message with the whole connection address |
| **Image** | A build argument, or a file copied and "deleted" in a later layer |
| **Artifact** | The whole folder is uploaded, with `.env` inside |
| **Cache** | Saved by one job and read by others |
| **Repository** | Committed by mistake, and still in the history |
| **Network** | Any program in the job simply sends it |

The last one is the reason why hiding is not enough. You must decide **who gets the secret at all**.

## As few steps as possible

```yaml
jobs:
  test:                       # runs everybody's code: no secrets
    ...
  deploy:                     # runs almost nothing
    environment: production   # released only for main, after approval
    steps:
      - run: ./deploy.sh
        env:
          TOKEN: ${{ secrets.DEPLOY_TOKEN }}   # this step only
```

1. Put it in the **step**, not at the top.
2. Put that step in a **job of its own**, without installing or testing.
3. Bind the secret to an **environment**, so that it is only released for the right branch and after approval.

## Better: do not have it

Ask of every secret whether it has to be here.

- **Cloud keys**: the pipeline can prove its identity and get a short-lived credential. That is the next topic.
- **Publishing tokens**: some package registries accept the same proof.
- **Database passwords**: the running service can fetch them from a secrets manager. The pipeline never needs to see them.

What remains gets an owner, a narrow purpose and an end date.

## When it happens

1. **Replace** the secret. Now, before anything else. As long as it works, someone can use it.
2. **Look** at how it was used, in the logs of the system it opens.
3. **Clean up** the log, the commit or the image.
4. **Prevent** the same way out next time.

Many people begin with number three. A deleted commit feels like a solution. But the value may have been copied within seconds, and then only number one helps.

**Practise it.** Replacing a secret that eleven systems share, for the first time, in the middle of the night, is unpleasant.

Scanners can stop a secret **before** it is stored: on the engineer's computer, when pushing, and in the pull request. They know many common formats. They do not know your home-made password.

## In a review

1. Which steps can read this secret, and which of them need it?
2. Who can change what those steps run?
3. Is there a way out through a log, an image or an artifact?
4. Could we do without it?
5. How long would it take to replace?
