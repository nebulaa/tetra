---
title: Pipeline threat modeling
level: intermediate
needs: [pipeline-as-target.how-ci-cd-works]
summary: |
  To protect a pipeline, follow a change from an engineer's keyboard to production and ask at every step who could interfere. Look for ways to change the source, the
  instructions, the inputs, the machine and the result. Separate jobs by how much they may do, put the strongest rights behind the most checks, and make sure that
  somebody would notice an unusual run.
sheets: [CI_CD_Security_Cheat_Sheet.md, Threat_Modeling_Cheat_Sheet.md]
resources:
  - {title: "SLSA, threats and mitigations", url: "https://slsa.dev/spec/v1.2/threats", type: doc, source: SLSA}
  - {title: "OWASP Top 10 CI/CD Security Risks", url: "https://owasp.org/www-project-top-10-ci-cd-security-risks/", type: doc, source: OWASP}
  - {title: "Common threat matrix for CI/CD pipelines", url: "https://github.com/rung/threat-matrix-cicd", type: doc, source: Mercari}
opener: >-
  You want to sneak one line into a company's product. You have the account of a junior engineer, and nothing else. At which points between their laptop and the
  customers could you try?
ideas:
  - id: follow-the-change
    title: How to begin
    idea: >-
      Draw the way of a change from the keyboard to the customer. Every arrow is a place where somebody could put something in, take something out or go round a check.
  - id: five-things-to-change
    title: What an attacker can change
    idea: >-
      The source, the instructions, the inputs from outside, the machine that builds, and the finished result. Each needs a protection of its own.
  - id: low-touches-high
    title: The most dangerous crossing
    idea: >-
      Where something anyone can influence flows into something with great rights. A test job that fills a cache which the release job reads is such a place.
  - id: rights-behind-checks
    title: How to arrange the jobs
    idea: >-
      Jobs that run untrusted code get nothing. The job that deploys gets the key, runs little code, and only after a review and an approval.
  - id: who-would-notice
    title: The forgotten question
    idea: >-
      A run at three in the morning, a workflow changed by someone new, a secret read by a new job. The platform records it. Is anybody looking?
checks:
  - q: What is poisoned pipeline execution?
    a: An attacker changes what a pipeline runs, through the workflow file or through scripts and files it uses, and so runs their own code with its rights.
  - q: Why should the deployment job be separate from the build job?
    a: The build runs a lot of code from many people. If it has no production credentials, that code cannot misuse them.
boss:
  questions:
    - ideas: [follow-the-change, five-things-to-change]
      q: >-
        Describe in words the way of a change through a typical pipeline, and name one possible attack at each of at least five points.
      rubric:
        - Covers the engineer's account or laptop, the repository, the workflow, the dependencies, the runner, the registry and the deployment
        - Names a fitting attack at each, such as a stolen session, a changed script, a malicious package or a replaced image
        - Says what each attack would gain
        - Notices that a protection at one point does not cover the next
      followups:
        - At which of your points would the attack be hardest to see?
    - ideas: [low-touches-high]
      q: >-
        Pull requests are tested in a job without any secrets. The release job, which has the keys, uses the same package cache to save time. Explain the danger and give two ways
        out.
      rubric:
        - Code in a pull request may be able to write into the cache, and the release job then runs what it finds there
        - So rights do not have to be stolen, since the powerful job brings the attacker's code in by itself
        - Let the release job build without a cache
        - Or keep separate caches which untrusted jobs cannot write to
      followups:
        - Where else do two jobs share something?
    - ideas: [rights-behind-checks]
      q: >-
        One job installs, tests, builds and deploys, with all keys. Take it apart. Which jobs do you make, what may each do, and how does the result get from one to the next?
      rubric:
        - Tests run with no secrets and read-only access
        - The build makes one artifact and records its digest
        - The deployment has the short-lived credential, runs hardly any code, and takes exactly that digest
        - An approval or a protected environment stands before the deployment
      followups:
        - What does the deployment job have to check about the artifact?
    - ideas: [who-would-notice]
      q: >-
        Name four events in a build system that you would want to be told about, and explain how you keep the number of messages bearable.
      rubric:
        - Good choices, such as changes to workflows in important repositories, new secrets or runners, protections switched off, deployments outside the normal way, new outside applications
        - Sends them to somebody who can judge them, with who, what and where
        - Leaves out normal events and starts with a few important repositories
        - Tests now and then whether a message really arrives
      followups:
        - Which of your four would an attacker cause first?
    - move: spot
      ideas: [low-touches-high, rights-behind-checks, five-things-to-change]
      q: >-
        This describes how a change reaches production. Mark the steps where someone with few rights can influence something with many.
      exhibit:
        title: How we ship, from the engineering handbook
        language: text
        text: |
          1. An engineer opens a pull request. One colleague reviews it.
          2. Tests run on GitHub's machines, with a read-only token and no secrets.
          3. Test jobs save their node_modules in the shared cache "deps", to be quicker next time.
          4. After the merge, the release job restores "deps", builds the image and signs it.
          5. The image is pushed under its commit number and under the tag "latest".
          6. The deployment job waits for approval by one of four people.
          7. It then starts whatever "latest" points to.
          8. The deployment uses a role that lasts fifteen minutes and can only update this service.
      problems:
        - find: '3. Test jobs save their node_modules in the shared cache "deps", to be quicker next time.'
          why: >-
            Test jobs run code from any pull request. What they put into the cache is code for the next step, before anybody has reviewed it.
        - find: '4. After the merge, the release job restores "deps", builds the image and signs it.'
          why: >-
            The job with the signing right runs what an unreviewed job left there. The signature then vouches for it.
        - find: '7. It then starts whatever "latest" points to.'
          why: >-
            The four people approved one version, and "latest" may have moved since. Deploy the exact digest that was approved.
    - ideas: [follow-the-change, five-things-to-change, rights-behind-checks]
      q: >-
        A small team says "We are eight people, and we trust each other. Do we need any of this?" What is your answer, and what is the least you would set up?
      rubric:
        - The danger is less the colleagues than their accounts, laptops and packages
        - A second look and protected main cost little, and stop a single stolen account
        - Production credentials are short-lived and only in the deployment job
        - Leaves out heavy processes that do not suit eight people, and says when to look again
      followups:
        - One of the eight is on holiday, and there is an emergency. How do they get a fix out?
---

## Follow the change

Threat modeling is covered in the Application Security Track. Here is the short version for a pipeline. Draw the way of a change, and at each arrow ask: **who could interfere here, and what would they get?**

```
laptop ─▶ repository ─▶ workflow ─▶ build ─▶ registry ─▶ deployment ─▶ customers
  │           │            │          │          │            │
stolen     merge       changed     bad       replaced      other
session    alone       script      package   image         version
```

## Five things to change

An attacker who wants something in your product can go for:

| Target | For example | What stops it |
|---|---|---|
| **The source** | A change with a hidden back door | Review by a second person, protected branches |
| **The instructions** | One extra line in the workflow or a script | The same, with stricter owners |
| **The inputs** | A malicious package, action or base image | Fixed versions, a waiting time, few sources |
| **The machine** | A program left on a reused runner | New machines for each job |
| **The result** | An image replaced in the registry | Signatures, and a check before starting |

A strong lock on one of them only moves the attacker to the next. That is why you look at the whole line.

## Where low touches high

Most real attacks on pipelines do not break anything. They find a place where something that **many can influence** flows into something with **great rights**:

- A pull request fills a **cache**, and the release job uses it.
- The title of an issue is put into a **command**, in a job with a write token.
- A test job uploads an **artifact**, and a second workflow with secrets opens it.
- A **tag** such as `latest` or `v3` is approved today and points somewhere else tomorrow.

When you review a pipeline, look for shared things: caches, artifacts, tags, machines, folders. For each, ask who can write and who believes what is written there.

## Arrange the jobs

| Job | Runs whose code? | Should have |
|---|---|---|
| Test | Everybody's | Nothing. A read-only token, no secrets |
| Build and sign | Reviewed code and its packages | The right to publish one artifact |
| Deploy | Almost none | A short-lived key for one service, after an approval |

The more code a job runs, the less it should be allowed to do.

Hand the result on by its **digest**, the fingerprint of its content. A name can be moved. A digest cannot.

## Would anybody notice?

Build platforms record what happens. Few companies look. Worth a message:

- a workflow changes in a repository that can deploy,
- a protection is switched off, even for five minutes,
- a new secret, runner or outside application appears,
- a deployment takes a way that is not the normal one,
- a job that never spoke to the internet begins to.

Start with the few repositories that reach production. Send the message to somebody who knows what is normal there.

## Keep it proportionate

Eight people who know each other do not need a committee. The threat is not that a colleague is evil. It is that a colleague's **account** is somebody else tonight. A protected main branch, a second pair of eyes, and a production key that exists for fifteen minutes in one job take an afternoon to set up. They stop most of this.

## In a review

1. Can we draw the way of a change, and does everybody agree on it?
2. Where do jobs with different rights share something?
3. Does the job with the strongest key run the least code?
4. Is what was approved exactly what is started?
5. Which event would wake somebody up?
