---
title: Job permissions
level: intermediate
needs: [secrets-and-identity.secrets-in-pipelines]
summary: |
  Every job gets a token for the repository, and often more rights than it needs. Start from nothing and add single permissions for each job. Remember the identity of the machine itself, which can
  have cloud rights nobody thinks of, and keep the jobs of different teams and different levels of trust on different machines.
sheets: [GitHub_Actions_Security_Cheat_Sheet.md, CI_CD_Security_Cheat_Sheet.md]
resources:
  - {title: "The GITHUB_TOKEN", url: "https://docs.github.com/en/actions/concepts/security/github_token", type: doc, source: GitHub}
  - {title: "Secure use of GitHub Actions", url: "https://docs.github.com/en/actions/reference/security/secure-use", type: doc, source: GitHub}
  - {title: "CICD-SEC-5, insufficient pipeline-based access controls", url: "https://owasp.org/www-project-top-10-ci-cd-security-risks/CICD-SEC-05-Insufficient-PBAC", type: doc, source: OWASP}
opener: >-
  A job checks spelling in the documentation. By default, it could also delete all releases. How does something like that happen, without anybody ever deciding it?
ideas:
  - id: token-in-every-job
    title: The key nobody asked for
    idea: >-
      The platform gives each job a token for the repository. It ends with the job, but while it lives, it can do whatever the permissions say.
  - id: start-from-nothing
    title: How to set permissions
    idea: >-
      Begin with none at the top of the workflow and add single ones to the job that needs them. Then a new job has nothing until someone decides otherwise.
  - id: what-write-means
    title: What write access is worth
    idea: >-
      Writing to contents can change code and releases. Writing to packages can replace what others install. Writing to pull requests can create trust, for example with an approval.
  - id: machine-has-identity
    title: The machine's own rights
    idea: >-
      Your own runner may have a cloud role, a place in the network and files from earlier jobs. Every job on it has those too, whatever the workflow says.
  - id: separate-by-trust
    title: Which jobs may share a machine
    idea: >-
      Only those you trust equally. Test jobs and deployments belong to different groups of runners, and a group should only accept certain repositories.
checks:
  - q: What does "permissions" with empty braces do in a GitHub workflow?
    a: The token gets no rights at all. Each job then has to be given what it needs.
  - q: Why does a job on your own server have rights that are not in the workflow?
    a: It can use whatever the server can use, such as a cloud role attached to the machine, its network connections, and files left there.
boss:
  questions:
    - ideas: [token-in-every-job, start-from-nothing]
      q: >-
        You find 200 workflows without any setting for permissions. How do you find out what this means, and how do you get to small permissions without stopping everybody's work?
      rubric:
        - Without a setting, the default of the organization or repository applies, so looks there first
        - Changes the default to reading, after finding the workflows that write
        - Moves in steps, first new repositories, then the important ones, with help for teams
        - Checks automatically that new workflows set their permissions
      followups:
        - A team says that they need "write all" to be fast. What do you ask them?
    - ideas: [what-write-means]
      q: >-
        Three jobs each want one permission. The first wants to write contents, the second packages and the third pull requests. For each, say what an attacker could do with it.
      rubric:
        - Contents, push code or tags, or change releases, as far as branch rules allow
        - Packages, publish a changed version that others install or deploy
        - Pull requests, comment, change or approve them if that is allowed, and so help a change through
        - Notes that branch rules and protected tags reduce the damage
      followups:
        - Which of them would you give to a job that installs packages from the internet?
    - ideas: [machine-has-identity]
      q: >-
        A workflow has no permissions and no secrets. It runs on the company's own server. An attacker gets code into the test. What can they still reach?
      rubric:
        - The cloud role of the machine, through the address where machines get their credentials
        - Internal systems that trust the network
        - Files, caches, containers and credentials from earlier jobs
        - May leave a program behind that waits for later jobs
      followups:
        - Which of these would a fresh machine for each job solve, and which not?
    - ideas: [separate-by-trust, machine-has-identity]
      q: >-
        Design the runners for a company with a public project, thirty internal services and one payment system. Say which machines exist and who may use them.
      rubric:
        - The public project uses the platform's machines and never the company's own
        - Internal test jobs get machines without rights that are new for each job
        - Deployments, and the payment system above all, have their own group, limited to certain repositories and workflows
        - Each group has only the network access and cloud rights it needs
      followups:
        - The payment team wants to use the general machines because they are faster. What do you say?
    - move: spot
      ideas: [start-from-nothing, what-write-means, machine-has-identity]
      q: >-
        This workflow checks pull requests of colleagues. Mark what gives it more than it needs.
      exhibit:
        title: .github/workflows/check.yml, acme/platform
        language: yaml
        text: |
          name: check
          on: pull_request
          permissions: write-all
          jobs:
            lint:
              runs-on: ubuntu-latest
              permissions:
                contents: read
              steps:
                - uses: actions/checkout@v6
                - run: npm ci && npm run lint
            test:
              runs-on: [self-hosted, deploy]
              steps:
                - uses: actions/checkout@v6
                - run: npm ci && npm test
      problems:
        - find: 'permissions: write-all'
          why: >-
            Every job without its own setting gets every right. The test job has none, so it can change code, releases and packages. Start with nothing.
        - find: 'runs-on: [self-hosted, deploy]'
          why: >-
            Tests run code that nobody has reviewed, and here they run on the machine used for deployments, with its network, its cloud role and its leftovers.
    - ideas: [start-from-nothing, separate-by-trust, token-in-every-job]
      q: >-
        Engineers complain that every new workflow fails at first, because a permission is missing. They want the old way back. How do you react?
      rubric:
        - Takes it seriously, since a rule that only annoys will be avoided
        - A missing permission shows itself at once, while one too many shows itself only in an attack
        - Offers templates with the right permissions for the usual jobs, and clear error messages or a short table
        - Keeps the rule, and measures whether the complaints go down
      followups:
        - Which permission would you never put in a template?
---

## The key nobody asked for

Each GitHub job receives a token, the `GITHUB_TOKEN`. You did not create it, and it is in no list of secrets. It speaks for the job at the repository, and it ends with the job.

That is a good design. The question is what it may do while it lives. If nobody has decided, a **default** decides, and in older organizations this may be "read and write everything".

## Start from nothing

```yaml
permissions: {}            # nothing, for every job

jobs:
  test:
    permissions:
      contents: read       # may read the code
  release:
    permissions:
      contents: write      # may create the release
      id-token: write      # may prove its identity
```

The first line is the important one. A job that somebody adds next year has **nothing** until a person decides.

The other way round, a job that is given too much works perfectly. No test fails. Nobody notices, except an attacker.

## What the permissions are worth

| Permission | In the wrong hands |
|---|---|
| `contents: write` | Push code, move tags, change what a release contains |
| `packages: write` | Replace an image or a package that others install |
| `pull-requests: write` | Comment, change, and approve if the settings allow it |
| `actions: write` | Start or cancel runs, delete logs |
| `id-token: write` | Ask for a proof of identity, and so enter the cloud if a role accepts this job |

Rules for branches still hold. A token with `contents: write` cannot push to a protected `main`, unless the rules let it pass. Two protections, and each covers for a mistake in the other.

## The machine has rights too

If you run your own runners, then what the workflow says is only half of the truth. The machine may have:

- a **cloud role**, which any program on it can ask for,
- a **place in the network**, next to internal systems,
- **files** from the last job, with keys in them,
- **Docker**, and with it often control over the whole machine.

A job with `permissions: {}` and no secrets has all of that. So look at the machine as at an employee, and ask what it is allowed to do.

## Who may share

Jobs on the same machine have to trust each other. So sort them:

| Group | For | Has |
|---|---|---|
| Platform's machines | Public projects, pull requests, tests | Nothing of ours |
| Own, general | Tests of internal services | New for each job, no cloud role |
| Own, deployment | Deploying from `main` | Its role, only for certain repositories |

The name of a group in a workflow is a **request**, and not a lock. Anyone who can edit a workflow can write `deploy` there. The lock is in the settings of the group, which say which repositories and workflows may use it.

## Small steps

Do not change 200 workflows in one afternoon. Set the default for **new** repositories to reading. Then take the ones that reach production. Offer a template for the three or four usual kinds of job, so that the right way is also the short way.

## In a review

1. Is there `permissions: {}` at the top, or at least a small setting?
2. Which job can write, and does it also run outside code?
3. What can the **machine** do that the workflow does not say?
4. Which jobs share it?
5. Who can choose the powerful runners?
