---
title: Third-party actions
level: intermediate
needs: [pipeline-as-target.source-control]
summary: |
  A ready-made action is somebody else's program that runs in your job. A version tag such as "v4" can be moved to different code at any time, and attackers have done that with popular actions. Fix the exact
  version, include the actions that your actions use, take only what you need, and give the job few rights in case it goes wrong all the same.
sheets: [GitHub_Actions_Security_Cheat_Sheet.md, CI_CD_Security_Cheat_Sheet.md]
resources:
  - {title: "Workflow dependency lockfiles", url: "https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles", type: doc, source: GitHub}
  - {title: "The tj-actions/changed-files compromise", url: "https://github.com/advisories/GHSA-mrrh-fwg8-r2c3", type: doc, source: GitHub Advisory Database}
  - {title: "zizmor, checks workflows for known mistakes", url: "https://docs.zizmor.sh/", type: tool, source: zizmor}
opener: >-
  Your workflow says "use version 4 of this tool", and it has worked for a year. This morning it does something else, although nobody on your team changed a line. How is that possible?
ideas:
  - id: runs-in-your-job
    title: What an action can do
    idea: >-
      Everything the job can. It is a program on the same machine, and it can read the secrets, the token, the files and the memory of the other steps.
  - id: tags-move
    title: Why a version is not a version
    idea: >-
      A tag is a label that its owner can put on different code. Whoever takes over the project can move all old labels at once, and everybody runs the new code on the next build.
  - id: fix-the-commit
    title: How to fix a version
    idea: >-
      Name the exact commit, whose number depends on the content. Or use a lockfile, which does this for every action. Then nothing changes until you change it.
  - id: actions-use-actions
    title: What a fixed commit can miss
    idea: >-
      An action can use other actions, by tag. So a fixed version can still load something new. A lockfile records these as well.
  - id: update-with-delay
    title: The other side of fixing
    idea: >-
      A fixed version also gets no repairs. Let a tool suggest updates, wait some days before taking them, and look at what has changed.
  - id: fewer-and-poorer
    title: What helps when everything else fails
    idea: >-
      Use few actions, and give their jobs few rights. A harmful action in a job without secrets is a nuisance. In a job with the cloud key, it is an incident.
checks:
  - q: What happened to the action tj-actions/changed-files in March 2025?
    a: Attackers moved many of its version tags to harmful code, which printed secrets from the build machine's memory into the logs. Projects that used it by tag ran that code.
  - q: Why does fixing the commit not make an action safe?
    a: It only makes sure that the code does not change. The code can have been harmful from the start, or can load other things while it runs.
boss:
  questions:
    - ideas: [runs-in-your-job, tags-move]
      q: >-
        Explain to an engineer why "uses: some-tool/setup@v4" is a decision about trust, and exactly whom they are trusting.
      rubric:
        - The action's code runs in the job with all its rights
        - The tag can point to other code tomorrow
        - Trusts everyone who can write to that project today and later, and the security of their accounts
        - And also the actions and packages that this one uses
      followups:
        - Does it help that the project has twenty thousand stars?
    - ideas: [fix-the-commit, actions-use-actions]
      q: >-
        All your actions are fixed to a commit. Then one of them is compromised, and you are affected all the same. Give two ways in which that can happen, and what would have helped.
      rubric:
        - The action uses another action by tag, or loads a program from the internet while it runs
        - An update tool suggested the harmful version, and somebody accepted it
        - A lockfile that includes indirect actions helps with the first
        - A waiting time and a look at the changes help with the second, and few rights help with both
      followups:
        - How would you check whether an action loads something while it runs?
    - ideas: [update-with-delay]
      q: >-
        One colleague wants to take updates on the day they appear, since they contain repairs. Another never wants to update, since updates contain attacks. Write the rule that both can live with.
      rubric:
        - Normal updates wait a few days, because harmful versions are often found quickly
        - Urgent security repairs are taken at once after a person has looked
        - A tool suggests the updates, so that nothing gets old unnoticed
        - Somebody looks at what changed, with more care for actions in powerful jobs
      followups:
        - Who decides what is urgent?
    - ideas: [fewer-and-poorer, runs-in-your-job]
      q: >-
        An engineer wants to add an action with 40 users that sends a message to the team chat when a deployment is finished. What do you suggest?
      rubric:
        - This can be done with one line of your own, so the action is not needed
        - It would run in the deployment job, the most powerful one
        - If it has to be used, puts it in a separate job which has only the chat address
        - Fixes the commit, and looks at the code and who maintains it
      followups:
        - When is a ready-made action better than your own ten lines?
    - move: spot
      ideas: [tags-move, runs-in-your-job, fewer-and-poorer]
      q: >-
        Mark the lines through which somebody outside the company can change what this release job does, without anyone here changing anything.
      exhibit:
        title: Release job, acme/assistant
        language: yaml
        text: |
          release:
            runs-on: ubuntu-latest
            permissions:
              contents: read
              id-token: write
            steps:
              - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683
                with:
                  persist-credentials: false
              - uses: quick-tools/list-changes@v45
              - run: npm ci --ignore-scripts
              - run: npx image-shrinker@latest dist/
              - uses: ./.github/actions/sign-in
              - run: ./deploy.sh
      problems:
        - find: '- uses: quick-tools/list-changes@v45'
          why: >-
            The tag can be moved to other code. This job can ask for cloud access, so that code would have it too. Fix the commit, or leave the step out.
        - find: '- run: npx image-shrinker@latest dist/'
          why: >-
            It fetches whatever is newest and runs it, past the lockfile. Make it a normal dependency with a fixed version.
    - ideas: [update-with-delay, fix-the-commit, fewer-and-poorer, tags-move]
      q: >-
        You are asked for a rule on outside actions for 300 repositories. What is allowed, who decides, and how is it enforced without a person reading every workflow?
      rubric:
        - A list of allowed sources, set in the organization's settings
        - The platform refuses actions without a fixed commit, or lockfiles are required
        - A quick way to have a new action checked, and a collection of checked ones
        - A tool checks workflows for known mistakes in each pull request, and suggests updates
      followups:
        - A team copies an action's code into its own repository to get round the rule. Is that worse or better?
---

## Somebody else's program

```yaml
- uses: some-tool/setup@v4
```

It looks like a setting. It means: **fetch a program that a stranger wrote, and run it here**. "Here" is your job, with its secrets, its token and its files.

There is no wall between the steps. A step can read what the others have left, and even the memory of the process that runs the job.

## What a tag is

`v4` is not a version. It is a **label**, and the project's owner can stick it onto different code whenever they like. That is even common, since `v4` is meant to be moved to each small update.

So your workflow stays the same, and what it runs does not.

### March 2025

An action called `tj-actions/changed-files` was used in more than 23,000 repositories. It lists which files have changed, nothing more. Attackers got write access and moved **many of its existing version tags** to a harmful commit. From then on, each build using one of these tags ran their code. It read secrets out of the machine's memory and printed them into the log, slightly encoded, so that the three stars did not appear.

In public repositories, everyone could read those logs.

It lasted from about the 12th to the 15th of March. According to CISA, a **second** action may have been the way in. Actions depend on each other, like packages do.

## Fixing the version

```yaml
- uses: some-tool/setup@8f4b7f84864484a7bf31766abe9204da3cbe65b3  # v4.2.0
```

That long number is calculated from the content. Nobody can put other content under it.

Two gaps remain:

1. The action may itself use another action **by tag**.
2. It may load something from the internet while it runs.

### The lockfile

GitHub now has the same thing for actions that package managers have had for years. A file, `.github/workflows/actions.lock`, records the exact commit of every action, **including the indirect ones**, and which repository it came from. A tool writes this file, and nobody edits it by hand. GitHub calls it the strongest protection available. Where you use it, you no longer need the long numbers in the workflow.

It is new, so look up whether your organization can use it. It does not cover reusable workflows. The second gap also stays open.

An organization can also **require** fixed commits in its settings. Then a workflow with a tag does not start.

## Updates, but not on the first day

Whoever fixes a version also gets no repairs. So let a tool such as Dependabot or Renovate suggest updates, and tell it to **wait a few days**. Harmful versions are often discovered within hours or days, by somebody who did not wait.

For an urgent security repair, a person can decide to be quicker.

## Few and poor

The best protections work even when all others have failed:

- **Few.** Does this need an action? Sending a message to a chat is one line. A line of your own cannot be taken over by a stranger.
- **Poor.** An action that lists changed files belongs in a job without secrets. It did not need any.

After the attack in 2025, there were two kinds of projects. Some had to replace all their keys. Others looked in the log and found nothing that mattered.

## In a review

1. Is each outside action fixed to a commit, or in a lockfile?
2. What do these actions load themselves?
3. Which of them run in a job with secrets, and do they have to?
4. How do updates arrive, and after how many days?
5. Which one could we replace with a line of our own?
