---
title: Runtime detection
level: advanced
needs: [deploy-and-operate.safe-deployment]
summary: |
  A program in production usually does the same few things. If it starts a shell, writes a new program file or connects to an unknown address, somebody should hear of it. Build programs so that this stands out, know what your
  pipeline changes itself, preserve traces before restarting, and connect each alarm with an action.
sheets: [Kubernetes_Security_Cheat_Sheet.md, Logging_Cheat_Sheet.md]
resources:
  - {title: "Falco, detects unusual behaviour at runtime", url: "https://falco.org/docs/", type: tool, source: Falco}
  - {title: "GuardDuty Runtime Monitoring", url: "https://docs.aws.amazon.com/guardduty/latest/ug/runtime-monitoring.html", type: doc, source: AWS}
  - {title: "Incident response recommendations, NIST SP 800-61 Rev. 3", url: "https://csrc.nist.gov/pubs/sp/800/61/r3/final", type: paper, source: NIST}
opener: >-
  Your neighbour goes to work at seven each day and comes home at six. Today, at three in the afternoon, somebody carries a television out of the house. You do not know what a burglar looks like. How do you know all the same?
ideas:
  - id: programs-are-boring
    title: Why it is easier with programs
    idea: >-
      A container with one program always does the same things. What it has never done before is therefore worth a look, without knowing any attack.
  - id: what-to-watch
    title: Four signs worth an alarm
    idea: >-
      A shell or tool starts. A program runs that was not in the image. It connects to an unknown address. It reads credentials that it never needed.
  - id: make-it-stand-out
    title: How to help your own detection
    idea: >-
      Images without a shell and tools, a file system that cannot be written to, and a short list of allowed connections. Then almost everything unusual is really unusual.
  - id: know-your-changes
    title: What the pipeline has to do with it
    idea: >-
      It knows what was deployed when, from which commit. With that, you can say whether something new comes from you.
  - id: keep-before-restart
    title: The first reflex is wrong
    idea: >-
      Restarting removes the trace and often not the cause. First isolate and preserve, then rebuild from a known state.
checks:
  - q: What does a tool like Falco watch?
    a: The calls that programs make to the operating system while running, for example starting a program or opening a file. It compares them with rules and raises an alarm.
  - q: Why is a read-only file system useful for detection?
    a: An attacker cannot easily place a new program there, and an attempt to write stands out.
boss:
  questions:
    - ideas: [programs-are-boring, what-to-watch]
      q: >-
        You may set exactly four alarms for a service that takes bookings and writes them to a database. Which, and what might be a harmless cause for each?
      rubric:
        - A shell or an unexpected program starts, harmless if a colleague is looking for a fault
        - A connection to an unknown address, harmless with a new partner
        - Use of the service's credentials from somewhere else, or for unusual actions
        - Unusually many records are read, harmless with a monthly report
        - Says how one would quickly tell harmless from harmful
      followups:
        - Which of the four would an experienced attacker avoid, and how?
    - ideas: [make-it-stand-out]
      q: >-
        An image contains a complete operating system, with a shell, a package manager and curl. The team says "we need it to look for faults". What do you suggest, and what does detection gain?
      rubric:
        - An image with only the program and what it needs
        - For looking for faults, a separate temporary container with tools, whose use is recorded
        - The start of a shell is then always an alarm, and an attacker has fewer tools
        - Fewer packages also mean fewer flaws and less noise from scanners
      followups:
        - The attacker brings their own tools. What helps against that?
    - ideas: [keep-before-restart]
      q: >-
        At night, a container is using far too much computing time and speaks to an unknown address. The colleague on duty wants to restart it. What do you say, and what do you do in which order?
      rubric:
        - Wait, since memory, processes and connections are lost with a restart
        - Cuts off the network, and keeps the container or a copy of its state
        - Limits its credentials, and looks at what they were used for
        - Finds the way in, before starting anew from the same image with the same hole
        - Weighs this against the damage of an outage, with a new copy taking over
      followups:
        - The platform replaces unhealthy containers automatically. What does this mean for your plan?
    - ideas: [know-your-changes, programs-are-boring]
      q: >-
        After each deployment, there are dozens of alarms, as programs do new things. After a week, nobody looks any more. How do you solve this?
      rubric:
        - Links alarms with deployments, so that it is visible which change came just before
        - Has the expected behaviour live with the code and be changed in the same pull request
        - Does not simply silence everything after a deployment, since that is the best time for an attack
        - Tests new behaviour in a test environment and learns from it there
      followups:
        - An attack comes in through a harmful package, with a deployment. How does it look in your system?
    - move: spot
      ideas: [what-to-watch, know-your-changes, programs-are-boring]
      q: >-
        The bookings service consists of one program called bookings, which speaks to its database and to payments.example. The last deployment was on 2 November. Mark the lines that worry you.
      exhibit:
        title: What happened in the container, 3 November
        language: text
        text: |
          01:58:10  bookings  connect  database:5432
          02:01:44  bookings  connect  payments.example:443
          02:06:02  bookings  connect  database:5432
          02:06:31  bookings  start    /bin/sh -c "id; uname -a"
          02:06:33  sh        read     /proc/self/environ
          02:07:15  sh        write    /tmp/.cache/kworker
          02:07:16  sh        start    /tmp/.cache/kworker
          02:07:20  kworker   connect  pool.coins.example:3333
          02:11:03  bookings  connect  payments.example:443
          02:16:40  bookings  connect  database:5432
      problems:
        - find: '02:06:31  bookings  start    /bin/sh -c "id; uname -a"'
          why: >-
            A booking program has no reason to start a shell. "Who am I, and where am I?" are an intruder's first two questions.
        - find: '02:06:33  sh        read     /proc/self/environ'
          why: >-
            That is where the environment variables are, and so the database password, if it was passed that way. Replace it.
        - find: '02:07:16  sh        start    /tmp/.cache/kworker'
          why: >-
            A program that is not in the image, just written, and named after a part of the system so that nobody notices.
        - find: '02:07:20  kworker   connect  pool.coins.example:3333'
          why: >-
            An unknown address. It looks like mining for digital coins, and the same way could carry off customer data.
    - ideas: [make-it-stand-out, keep-before-restart, what-to-watch, know-your-changes]
      q: >-
        A detection tool is to be introduced. The budget is enough for the tool or for one more person who deals with its alarms. What do you recommend, and why?
      rubric:
        - An alarm that nobody deals with changes nothing
        - Suggests using what the cloud provider or free tools offer, and the person for a few good rules
        - Begins by making images smaller and connections fewer, which costs little and helps both
        - Describes for each alarm who does what, and practises this
      followups:
        - Management buys the tool. How do you make the best of it?
---

## The neighbour's television

You do not need to know what burglars look like. You know what your neighbour **usually** does, and this is not it.

With people, this is hard. They have moods and holidays. **Programs are boring.** A container that takes bookings speaks to its database and to the payment service, day and night, for years. If it opens a shell at two in the morning, you do not need a list of attacks to know that something is wrong.

## Four signs

| Sign | Why |
|---|---|
| A **shell** or a tool like `curl` starts | Programs seldom need one, intruders nearly always do |
| A program runs that was **not in the image** | Someone brought it along |
| A connection to an **unknown address** | Taking orders, or carrying something out |
| **Credentials** are read or used in a new way | That is what most of them are after |

Tools for this watch the calls that programs make to the operating system. **Falco** is a free one for this. Cloud providers offer it too. AWS GuardDuty can, for instance, report that a newly written program was started in a container.

It is a good idea to begin with these four, and not with four hundred.

## Help yourself

Detection becomes easy if there is little to see normally:

- **A small image.** Only the program, no shell, no package manager. Then each start of a shell is an alarm, and an intruder finds no tools.
- **A file system that is read-only.** Nothing new can simply be put there.
- **Few allowed connections.** Everything else fails, and the failure is a sign.
- **No administrator.**

"But we need a shell to look for faults." Then start a separate container with tools beside it, for this purpose, and record it.

## What has the pipeline to do with it?

The pipeline knows **what changed, and when**. An alarm two minutes after a deployment is different from one on a quiet Sunday. So let each deployment leave an entry with time, digest and commit, in the place where alarms arrive.

Do not take the easy way out and silence everything for an hour after each deployment. A harmful package arrives **with** a deployment. That is exactly the hour in which you should look.

Better still, write down what a service may do, next to its code. If it needs a new address, that goes into the same pull request. Then a surprise is really a surprise.

## Do not restart yet

The first reflex at night is a restart. It helps against faults. After a break-in,

- it **deletes** what was in memory, the processes and the connections,
- it does **not close** the way in. In a quarter of an hour, they are back.

Rather, in this order:

1. **Cut off** the network, and take it out of traffic. A new copy can take over.
2. **Preserve** the container or a copy of its state.
3. **Block and replace** the credentials that it had.
4. **Find the way in.** Then rebuild from a known state, without the hole.

Many platforms delete sick containers **by themselves**. Find out beforehand how you can stop that for one of them.

## Each alarm needs an answer

An alarm without an owner is a sound. For each of your four, write down on one page who gets it, how to tell harmless from harmful, and what the first step is. Then cause it once on purpose. Start a shell in a test container, and look at the clock until somebody calls.

## In a review

1. What does this service normally do, and is it written down?
2. Which four events would raise an alarm?
3. Who gets it at three at night, and what do they do first?
4. Can we preserve a container before the platform deletes it?
5. When did we last cause an alarm on purpose?
