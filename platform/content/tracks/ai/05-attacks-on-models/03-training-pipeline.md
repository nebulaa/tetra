---
title: Securing the training pipeline
level: advanced
needs: [data-and-rag.data-poisoning]
summary: |
  A model is built, like software, from sources by machines with powerful rights. Training
  environments are often less protected than production, although they hold the most valuable
  data and produce what production trusts. Known origin, separated jobs, few rights, signed
  results and a release that somebody approves carry over from CI/CD almost unchanged.
sheets: [Secure_AI_Model_Ops_Cheat_Sheet.md, CI_CD_Security_Cheat_Sheet.md]
resources:
  - {title: "Secure AI/ML Model Ops Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Secure_AI_Model_Ops_Cheat_Sheet.html", type: doc, source: OWASP}
  - {title: "Secure Software Development Practices for Generative AI (SP 800-218A)", url: "https://csrc.nist.gov/pubs/sp/800/218/a/final", type: doc, source: NIST}
  - {title: "Securing AI Model Weights", url: "https://www.rand.org/pubs/research_reports/RRA2849-1.html", type: paper, source: RAND}
  - {title: "MITRE ATLAS", url: "https://atlas.mitre.org/", type: doc, source: MITRE}
opener: >-
  A bakery locks its shop carefully. The flour is delivered at the back door, which is open all night. What does that
  have to do with training a model?
ideas:
  - id: a-build-like-others
    title: What training really is
    idea: >-
      A build. Data and code go in, a file comes out that others trust. So everything you know about safe
      pipelines applies here too.
  - id: lab-is-production
    title: Why the lab needs protection
    idea: >-
      Notebooks and experiments often hold the real data and wide rights, with fewer checks. Whoever gets in there
      does not need production any more.
  - id: jobs-get-little
    title: How a training job should run
    idea: >-
      With read access to its data, write access to one new place, and no open network. For this job only, and then
      the rights are gone.
  - id: trace-it-back
    title: What you must be able to say
    idea: >-
      For each model in use, which data, which code, which settings and which job. Without this, you cannot say
      after an incident which models are affected.
  - id: gate-before-use
    title: The step into production
    idea: >-
      A registry that takes in only signed results from the pipeline, tests that count, and a person who approves.
      Nobody copies a file from their laptop.
  - id: weights-are-the-crown
    title: Protecting the result
    idea: >-
      The weights are one file, and whoever has it has the model for good. Few may read it, each read is recorded,
      and large transfers raise an alarm.
checks:
  - q: Which parts of a training pipeline need protection?
    a: The data, the code and its packages, the machines and their rights, the intermediate results, the registry with finished models, and the step into production.
  - q: Why record which data and code a model came from?
    a: So that you can tell after an incident which models are affected, train again without the bad part, and notice a model that did not come from the pipeline.
boss:
  questions:
    - ideas: [a-build-like-others]
      q: >-
        You know how to secure a pipeline that builds software. What can you carry over to the training of models, and what is new?
      rubric:
        - Carries over fixed versions, separated jobs, short-lived rights, signatures and approval
        - Data is a source as well, and it is large, often changing and hard to review
        - The result cannot be read, so tests of behaviour replace a look at the code
        - Training the same thing twice does not always give the same file, so the origin must be recorded
      followups:
        - What takes the place of a code review for data?
    - ideas: [lab-is-production, jobs-get-little]
      q: >-
        A data scientist's laptop has been taken over. On it was a key for the training environment. Describe what the attacker can do in a typical setup, and how it would be in a good one.
      rubric:
        - Typically reads all training data, changes data or code, and replaces a model
        - Can also use the expensive machines for their own purposes
        - In a good setup, there are no long-lived keys on laptops, and people sign in with a second factor
        - People can start jobs, and only the jobs can read the data they need
        - Only the pipeline can write into the registry, so the finished models are safe
      followups:
        - What do scientists lose in the good setup, and how do you make up for it?
    - ideas: [trace-it-back]
      q: >-
        You learn that one of your data sources had been tampered with since March. Which questions do you have to answer, and what must have been recorded for that?
      rubric:
        - Which models were trained with this source since March, and where they are in use
        - Which version of the data went into each of them
        - Goes back to a model from before, or trains again without the source
        - Looks at what the affected models decided in the meantime
        - Needs for each model its data versions, code, settings and job
      followups:
        - A model was trained further on the basis of an affected one. Is it affected?
    - ideas: [gate-before-use, trace-it-back]
      q: >-
        A scientist has found a better model on Friday evening and wants to put it into production by hand, since the pipeline takes four hours. The old model costs the company money every hour. What do you say?
      rubric:
        - Asks how much is lost in four hours, compared with an unknown model
        - Without the pipeline, there is no origin, no tests and no signature
        - Offers a way for urgent cases that is short and still signed and recorded, or going back to an older approved model
        - Makes the pipeline faster if that comes up often
      followups:
        - They have already done it. How would you notice?
    - ideas: [weights-are-the-crown]
      q: >-
        Your company has trained its own model for two million euros. List who and what can read the file with the weights, and how you would protect it.
      rubric:
        - The storage, the training jobs, the servers that answer questions, backups, and the people who run them
        - Few may read it, for a limited time, with a second person for exceptions
        - Records each access, and raises an alarm at large transfers to the outside
        - Encrypts it, with the key kept apart from the file
        - Reduces copies on test machines and laptops
      followups:
        - The servers have to read it all the time. How do you protect it there?
    - move: spot
      ideas: [jobs-get-little, gate-before-use, lab-is-production, trace-it-back]
      q: >-
        This is the training job of the model that estimates missed appointments. Mark what makes it easy to steal data or to slip in a changed model.
      exhibit:
        title: Training job, acme/platform
        language: yaml
        text: |
          name: train-missed-visits
          start: by hand or each Sunday
          code:
            repository: acme/platform
            commit: recorded with the result
          packages:
            file: requirements.lock, with digests
          identity:
            role: ml-admin
            valid: 90 days, shared by the team
          data:
            source: s3://qh-warehouse/, everything
            access: read
            version: latest
          network:
            outgoing: private endpoints only
          result:
            format: safetensors
            registry: models/missed-visits
            who_can_write: pipeline, all data scientists
          release:
            tests: compared with the model in use
            approval: one person from the team
      problems:
        - find: 'role: ml-admin'
          why: >-
            A training job needs to read some data and write one file. An administrator's role gives everything to whoever gets into the job.
        - find: 'valid: 90 days, shared by the team'
          why: >-
            A shared key that is valid for months gets copied and tells nobody who used it. Give each run its own rights that end with it.
        - find: 'source: s3://qh-warehouse/, everything'
          why: >-
            The job sees all the company's data in order to estimate missed appointments. Give it the one table it needs.
        - find: 'version: latest'
          why: >-
            Afterwards, nobody can say what the model was trained with. Fix a version and record it with the result.
        - find: 'who_can_write: pipeline, all data scientists'
          why: >-
            Anybody in the team can put a file from a laptop next to the real ones. Only the pipeline should write there.
---

## The open back door

The bakery's shop has a good lock. The flour comes in through the back door, which stands open. Whoever wants to spoil the bread does not go to the shop.

Many companies protect the interface of their model, and forget the place where it is made:

```
data ──┐
code ──┼─▶ TRAINING ─▶ file with weights ─▶ registry ─▶ production
packages ┘     ▲
         rights, machines, network
```

Each arrow is a place where somebody can add or take out something.

## It is a build

If you know how to protect a software pipeline, you know most of it already.

| Software | Model |
|---|---|
| Source code | Data **and** code |
| Packages with fixed versions | The same, plus base models |
| Build job with few rights | Training job with few rights |
| Signed image | Signed file with weights |
| Tests | Tests of behaviour |
| Review of a change | Hardly possible for a million rows |

The last row is the difference. Nobody can read a million rows, and nobody can read weights. So the **origin** has to be right, and behaviour has to be tested.

## The lab

A lab is meant to be free. Quickly try something, install a package, load all the data. For this reason, it often has **real data, wide rights and few checks**. For an attacker, that is better than production.

You need not take the freedom away. Separate it:

- **To play**: invented or reduced data, free choice of packages, no way into production.
- **To train for real**: a job, started from checked code, with real data. People start it, and do not sit inside.

Machines for training are **expensive**, too. Keys for them get stolen in order to mine or to train something else.

## A job with little

1. **Read** the one table, in a fixed version.
2. **Write** to one new place.
3. **No open network.** Packages come from your own store.
4. **Rights for this run**, and they end with it.
5. **Leave nothing behind**, such as copies, intermediate results and logs with data in them.

## Being able to say where it comes from

For each model in use, write down:

- the **version of the data**, and where it came from
- the **code**, packages and settings
- the **base model**, if there was one
- the **job**, and who started it
- the **results of the tests**

You do not need it on ordinary days. You need it on the day when somebody says "this source has been tampered with since March".

## The gate

Between the lab and production, there is a **registry**. Only the pipeline can write to it. It signs what it puts in. Production takes nothing without a valid signature, and compares the new model with the old before a person approves.

If somebody can copy a file there by hand, all the rest is decoration.

## The file

In the end, there is a file with the weights. All the work is in it. Whoever has copied it **has it for good**. You cannot change its password.

- Few people and services may read it, and each read is recorded.
- Watch **large transfers**. The file is big, and that helps you.
- Mind the copies on test machines and in backups.

How far you go depends on who would want it. A study by RAND describes 38 ways to get at weights, and five levels of protection, up to the one against the most capable states. For a model that estimates missed appointments, the first ones will do.

## In a review

1. Who can change data, code or packages, and who would notice?
2. What can a training job reach apart from its task?
3. Can we name data, code and job for each model in use?
4. Is there a way into production around the pipeline?
5. Who has read the file with the weights this month?
