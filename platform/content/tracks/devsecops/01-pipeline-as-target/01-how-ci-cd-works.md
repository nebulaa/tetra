---
title: How CI/CD works
level: beginner
needs: []
summary: |
  A pipeline takes code from a repository, builds and tests it, and puts it into production, without a person in between. To do that, it runs code, holds
  secrets and may change live systems. So whoever can influence what it runs can do what it can do. The instructions are in files next to the code, which means
  that changing a file can change production.
sheets: [CI_CD_Security_Cheat_Sheet.md, GitHub_Actions_Security_Cheat_Sheet.md]
resources:
  - {title: "Understanding GitHub Actions", url: "https://docs.github.com/en/actions/get-started/understand-github-actions", type: doc, source: GitHub}
  - {title: "OWASP Top 10 CI/CD Security Risks", url: "https://owasp.org/www-project-top-10-ci-cd-security-risks/", type: doc, source: OWASP}
  - {title: "CI/CD Goat, a vulnerable pipeline to practise on", url: "https://github.com/cider-security-research/cicd-goat", type: lab, source: Cider Security}
opener: >-
  When an engineer at a modern company presses "merge", the change is live ten minutes later. No human touches anything in between. What must the machine in
  the middle be allowed to do for that to work?
ideas:
  - id: code-runs-code
    title: What a pipeline really is
    idea: >-
      A program that runs other people's code when something happens. Installing packages, tests and builds are all code, and all of it runs with the pipeline's
      rights.
  - id: powerful-account
    title: Why it is so attractive
    idea: >-
      It has three things at once, which are the source, the secrets and a way into production. No single engineer usually has all three.
  - id: instructions-are-code
    title: Who decides what it does
    idea: >-
      Whoever can change the workflow file, or a script the file calls. Those files deserve as much care as production, since they control it.
  - id: pieces-from-elsewhere
    title: What comes in from outside
    idea: >-
      Actions, packages, base images and tools, written by strangers and loaded fresh on each run. Each can run code in your build.
  - id: runner-is-the-place
    title: Where it all happens
    idea: >-
      On a runner, a machine that does the job. If it is new for every job, nothing stays behind. If it is reused, one job can leave something for the next.
checks:
  - q: What do CI and CD stand for?
    a: Continuous integration, which builds and tests every change, and continuous delivery or deployment, which brings it towards or into production automatically.
  - q: What is a runner?
    a: The machine that carries out a pipeline's jobs. It can be provided by the platform or run by you.
boss:
  questions:
    - ideas: [code-runs-code, powerful-account]
      q: >-
        A colleague says "Our pipeline only runs tests, so it is not a security matter." What do you ask, and what might you find?
      rubric:
        - Asks which secrets and permissions the job has, since they are often given to all jobs alike
        - Points out that tests and installing packages run code, including code by strangers
        - Asks whether it can write to the repository, to caches or to artifacts that other jobs use
        - Asks where it runs and what that machine can reach
      followups:
        - What would a test job that you are not worried about look like?
    - ideas: [instructions-are-code]
      q: >-
        Production can only be changed through the pipeline. Is production then safe from a single dishonest or phished engineer? Explain.
      rubric:
        - Not if that engineer can change the workflow or its scripts and merge alone
        - Whoever controls the instructions acts with the pipeline's rights
        - A second person must look at changes, workflow files included
        - Rights of the pipeline and approval for production limit what remains
      followups:
        - How could the engineer hide it in a change that looks harmless?
    - ideas: [pieces-from-elsewhere, code-runs-code]
      q: >-
        Count the places from which outside code enters a typical build of a web application, and say which one would worry you most.
      rubric:
        - Names packages and their own dependencies, install scripts, actions, base images and downloaded tools
        - Each runs during the build with the job's rights
        - Chooses one with reasons, for example how easily it changes without notice or how many people control it
        - Mentions that fixing versions helps with unnoticed changes
      followups:
        - Which of them could you do without?
    - ideas: [runner-is-the-place]
      q: >-
        Compare a runner that the platform provides new for each job with one large server of your own that does all jobs. What does each mean for an attacker?
      rubric:
        - A new one takes everything with it when it goes, so the attacker has only the time of the job
        - The server keeps files, processes and credentials between jobs, so one bad job can reach others
        - Your own often stands inside the network and reaches internal systems
        - Names a reason to run your own anyway, and what it then needs
      followups:
        - What would you clean up between two jobs, and why is that hard to get right?
    - move: spot
      ideas: [powerful-account, instructions-are-code, pieces-from-elsewhere]
      q: >-
        This workflow runs for every push to any branch. Mark the lines that give an attacker with one ordinary engineer's account a way into production.
      exhibit:
        title: .github/workflows/build.yml
        language: yaml
        text: |
          name: build
          on: push
          permissions:
            contents: read
          jobs:
            build:
              runs-on: ubuntu-latest
              env:
                AWS_ACCESS_KEY_ID: ${{ secrets.PROD_KEY_ID }}
                AWS_SECRET_ACCESS_KEY: ${{ secrets.PROD_SECRET }}
              steps:
                - uses: actions/checkout@v6
                - run: npm ci
                - run: npm test
                - run: npm run build
                - run: curl -s https://tools.example/deploy.sh | bash
      problems:
        - find: 'AWS_SECRET_ACCESS_KEY: ${{ secrets.PROD_SECRET }}'
          why: >-
            Every step has the production key, on every branch. Anybody who can push a branch can change the workflow or a test and use it.
        - find: '- run: curl -s https://tools.example/deploy.sh | bash'
          why: >-
            Whatever that address returns today runs with the production key. Its owner, or whoever takes it over, can change it at any time.
    - ideas: [powerful-account, runner-is-the-place, instructions-are-code]
      q: >-
        Imagine that you control one pipeline run in a company for five minutes. Describe what you would look for and take, and what the company could have done so that
        you leave with little.
      rubric:
        - Looks for secrets in the environment, tokens, cloud credentials, caches and the network around the runner
        - Would use write access to change code, releases or later builds
        - The company gives each job only its own short-lived credentials and few permissions
        - It limits outgoing connections and records and alerts on unusual use
      followups:
        - Which of these measures would be cheapest to add tomorrow?
---

## From merge to live

```
engineer ─▶ repository ─▶ pipeline ─▶ artifact ─▶ production
                          build        image or
                          test         package
```

**Continuous integration** (CI) builds and tests every change. **Continuous delivery** (CD) takes the result towards production. Together they are called the **pipeline**.

It is wonderful. A fix reaches customers in ten minutes, in the same way every time. And it means that a **machine** is allowed to change production, all day, without asking.

## The words

| Word | Meaning |
|---|---|
| **Workflow** | The file with instructions, stored next to the code |
| **Trigger** | What starts it: a push, a pull request, a time of day |
| **Job** | A group of steps on one machine |
| **Step** | One command, or one ready-made piece |
| **Action** | A ready-made piece, often written by somebody else |
| **Runner** | The machine that does the work |
| **Artifact** | What comes out, such as a container image |
| **Secret** | A credential the platform hands to a job |

These are GitHub's words. Other systems have the same things under other names.

## Three things in one place

Think about what the pipeline has:

1. **The source.** It reads it, and often may write to it.
2. **The secrets.** Keys for the cloud, the registry, the database.
3. **A way into production.** That is its purpose.

Hardly any person in the company has all three. The pipeline does. If an attacker could choose one account, it would be this one. And their change would arrive at every customer as a normal update, properly built and signed.

## It runs code. All of it is code

`npm install` sounds like a download. It can run scripts from each package. Tests are programs. The build is a program. All of it runs **with the rights of the job**.

So the question is never only "do we trust the pipeline?" It is "whose code runs in it?"

- your engineers'
- everybody's who has written one of your packages, and one of *their* packages
- the authors of the actions you use
- the makers of the base image
- perhaps **strangers**, through pull requests

## The instructions are in a file

`.github/workflows/deploy.yml` says what happens. Whoever can change that file, or a script it calls, tells the pipeline what to do.

It looks like a detail of configuration. It is the control panel of production. Give it the same care: a second person looks at every change, and few people can approve it.

## The runner

All of this happens on some machine.

- **Provided by the platform**: new for each job, and then thrown away. What an attacker leaves behind disappears.
- **Your own**: often stands in your network, and is often reused. A bad job can leave a program that waits for the next job, the one with the keys.

The module on poisoned pipelines says more about this.

## What can go wrong

OWASP keeps a list of the ten most important risks for pipelines. In plain words, they come down to a few questions, and the rest of this Track goes through them:

| Question | Module |
|---|---|
| Can one person get code into production alone? | Pipeline basics |
| What do its keys open, and for how long? | Secrets and identity |
| Can strangers make it run their code? | Poisoned pipelines |
| What do we take in from outside? | Dependencies |
| Is what we ship what we built? | Build integrity |
| Would anybody notice? | Deploy and operate |

## In a review

1. What can this pipeline change?
2. Which secrets can each **job** read, as opposed to the pipeline as a whole?
3. Who can change the instructions, and who has to agree?
4. Whose code runs here?
5. What stays on the machine afterwards?
