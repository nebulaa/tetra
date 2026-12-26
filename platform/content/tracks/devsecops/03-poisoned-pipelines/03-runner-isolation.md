---
title: Runner isolation
level: advanced
needs: [poisoned-pipelines.malicious-pull-requests]
summary: |
  Jobs influence each other through what they share, such as machines, caches, artifacts and networks. A reused build machine can be infected by one job and rob the next. Use a fresh machine for each job, keep
  trusted and untrusted jobs apart, treat caches and artifacts as input, and limit where a build machine can connect to.
sheets: [GitHub_Actions_Security_Cheat_Sheet.md, CI_CD_Security_Cheat_Sheet.md]
resources:
  - {title: "Self-hosted runners reference, with ephemeral and just-in-time runners", url: "https://docs.github.com/en/actions/reference/runners/self-hosted-runners", type: doc, source: GitHub}
  - {title: "The monsters in your build cache", url: "https://adnanthekhan.com/2024/05/06/the-monsters-in-your-build-cache-github-actions-cache-poisoning", type: doc, source: Adnan Khan}
  - {title: "SLSA, requirements for build platforms", url: "https://slsa.dev/spec/v1.2/build-requirements", type: doc, source: SLSA}
opener: >-
  A hotel gives the same room to a new guest each night. What has to happen between two guests so that the second one is safe from the first? And what can no cleaning ever find?
ideas:
  - id: leftovers
    title: Why reused machines are dangerous
    idea: >-
      A job can leave a program running, change a tool or read files left by others. The next job, perhaps the one with the keys, works on a machine that belongs to somebody else.
  - id: fresh-every-time
    title: The simplest solution
    idea: >-
      One new machine for each job, destroyed afterwards. It must really be new. A runner that registers again on the same disk has only changed its name.
  - id: caches-carry
    title: What travels between jobs all the same
    idea: >-
      Caches and artifacts. If an untrusted job can write what a trusted one reads, the isolation of the machines does not help. Release jobs should build without a cache.
  - id: way-out
    title: Limiting where a job can connect
    idea: >-
      Most builds need few addresses. Allow those and report the rest. Stolen secrets have to leave the machine somehow, and this is where you see it.
  - id: containers-are-thin
    title: Whether a container is enough
    idea: >-
      It is a thin wall, since containers share the machine's kernel. With access to the Docker socket or with extra privileges, there is no wall at all.
  - id: network-position
    title: Where the machine stands
    idea: >-
      A runner within the internal network carries every job, even a stranger's, past the firewall. Give build machines a network of their own.
checks:
  - q: What is an ephemeral runner?
    a: A runner that takes a single job and is then removed. It only protects if the machine below it is new each time as well.
  - q: Why should a release job not use a shared cache?
    a: Less trusted jobs may have written to it. The release would then run or ship what they put there.
boss:
  questions:
    - ideas: [leftovers, fresh-every-time]
      q: >-
        A company has six large build servers that run every job, and deletes the work folder after each. Explain what can still pass from one job to the next.
      rubric:
        - Programs left running, scheduled tasks and changed tools or settings outside the folder
        - Credentials in the home folder, and images and layers in Docker
        - Caches of package managers
        - Suggests new machines for each job instead of longer cleaning lists
      followups:
        - The team says new machines take four minutes to start. What can be done?
    - ideas: [caches-carry]
      q: >-
        Every job runs on a fresh machine. An attacker still gets from a test job to the release. Describe the way, and close it.
      rubric:
        - The test job writes changed content into a cache or artifact that the release job reads
        - The release job trusts it and runs or ships it
        - The release job builds everything itself, without caches from less trusted jobs
        - Artifacts are handed over with a checked digest from a trusted build
      followups:
        - How much slower may a release become because of this?
    - ideas: [way-out, network-position]
      q: >-
        You may set rules for the network of your build machines. What do you allow, how do you find out what is needed, and what do you do with the rest?
      rubric:
        - First records where jobs connect, then allows those addresses
        - Usually the code platform, the package registry or an internal copy of it, and the deployment target
        - Reports or blocks the rest, beginning with the most powerful jobs
        - No access to internal systems, other than those a job needs
      followups:
        - The attacker sends the secret to an allowed address, such as a public repository. What now?
    - ideas: [containers-are-thin]
      q: >-
        "Each job runs in its own container, so the jobs are isolated." The container has access to the machine's Docker socket, because it builds images. What do you answer?
      rubric:
        - Whoever can use the socket can start a container with full access to the machine
        - So each job effectively controls the machine and all other jobs on it
        - Builds images with a tool that needs no such access, or uses a virtual machine for each job
        - Even without the socket, a container is a thinner wall than a virtual machine
      followups:
        - For which jobs would a container without extra rights be good enough?
    - move: spot
      ideas: [leftovers, caches-carry, containers-are-thin, network-position]
      q: >-
        This describes how the company's own runners are set up. Mark what lets one job reach another, or reach the company.
      exhibit:
        title: Build machines, as documented by the platform team
        language: text
        text: |
          Machines     6 virtual machines, rebuilt from a template each quarter
          Jobs         Each job runs in its own container, removed afterwards
          Images       Containers get /var/run/docker.sock, for building images
          Repositories All internal ones. Public repositories are blocked
          Workspace    Deleted after every job
          Cloud rights None on the machine. Jobs sign in for themselves
          Network      Same network as the internal tools and the database
          Outgoing     Everything is recorded, unknown addresses raise an alarm
          Updates      Installed every night
      problems:
        - find: 'Machines     6 virtual machines, rebuilt from a template each quarter'
          why: >-
            What an attacker leaves on a machine stays for up to three months and meets every job in that time. Make a new machine for each job.
        - find: 'Images       Containers get /var/run/docker.sock, for building images'
          why: >-
            With this socket, a job can start a container that controls the whole machine. The containers no longer separate anything.
        - find: 'Network      Same network as the internal tools and the database'
          why: >-
            Every package that a build installs runs next to the database. Build machines need a network of their own.
    - ideas: [fresh-every-time, way-out, network-position, containers-are-thin]
      q: >-
        Your company needs its own runners for some jobs. Describe a setup you would defend, and which jobs should still not run there.
      rubric:
        - A new virtual machine for each job, from a maintained template, and destroyed afterwards
        - Separate groups for tests and deployments, with their own networks and rights
        - Limited and recorded connections to the outside
        - No pull requests from outside, and no public repositories
      followups:
        - What does this cost compared to the platform's machines, and who should decide?
---

## What jobs share

You have separated your jobs. Tests have no secrets, and only the release may deploy. But are they really separate? Look at what they **share**:

```
test job ──┬── the same machine ───┬── release job
           ├── the same cache ─────┤
           ├── an artifact ────────┤
           └── the same network ───┘
```

Each of these lines is a way from left to right.

## The reused machine

Your own build machine often runs one job after the other. After each, the work folder is deleted. What stays?

- a program that is still **running**,
- a tool that has been **replaced**: the next job calls `git`, and it is not git,
- a scheduled task,
- credentials in the **home folder**,
- images and layers in **Docker**.

A list of things to clean is never complete. The attacker only needs one place you did not think of.

### Fresh each time

The better way is to throw the machine away. One job, one machine, gone. The platform's own runners work like that.

If you run your own, there are **ephemeral** and **just-in-time** runners. They take one job and sign off. But look closely at what is new. If the same disk comes back under a new name, then nothing is new. GitHub's documentation warns of exactly that, since runners on reused hardware can reveal what was there before.

**In public repositories, do not use your own runners.** GitHub says "almost never".

## Caches and artifacts

New machines do not help if something is carried from one to the other.

A **cache** saves downloaded packages, so that the next build is quicker. Who may write to it? If a test job for unreviewed code may, and the release job reads it, then unreviewed code is in your release. This is **cache poisoning**.

- **Release jobs build without a cache.** It costs minutes.
- **Artifacts** are input. Take them only from a trusted job and compare the digest.

GitHub limits which runs may write to which cache, and has tightened this. Do not build your safety on knowing the details.

## Is a container enough?

| Wall | How thick |
|---|---|
| A folder for each job | None |
| A container | Thin, all share one kernel |
| A container with the **Docker socket** or `--privileged` | None, it can control the machine |
| A virtual machine | Thick |

The third line is very common, because jobs want to build images. There are tools that can do this without such access.

For tests by colleagues, a normal container is usually fine. Between a stranger and a deployment, take a virtual machine.

## The way out

A stolen secret is worthless as long as it stays on the machine. It has to get out. Most builds need only a handful of addresses, which are the code platform, the package registry and the target.

1. **Record** where jobs connect, for two weeks.
2. **Report** what is new.
3. **Block** it, first in the jobs with the strongest rights.

It is not perfect. An attacker can use an address that is allowed, such as a public repository. But the simple attacks fail, and you get to know about them.

## Where does it stand?

Your own runner often stands in the internal network, "because it has to reach the test system". So each package that any build installs has a seat **behind your firewall**. Give the machines their own network, and allow single connections from there.

## In a review

1. What is left on the machine after a job, and is it really a new one?
2. Which jobs write to a cache, and which read it?
3. Does any job have the Docker socket or extra privileges?
4. What can a build machine reach within the company?
5. Would we notice a build that connects to an unknown address?
