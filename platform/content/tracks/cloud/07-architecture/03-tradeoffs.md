---
title: Security trade-offs
level: architect
needs: [architecture.guardrails, detection.incident-response]
summary: |
  At scale, security is a matter of where to spend limited effort. Every control has a cost in
  money, engineering time and friction, and the job is to buy the most risk reduction for it.
  That means ranking risks by likelihood and impact, preferring controls that fix a whole class
  of problem by default, building paved roads so the secure way is the easy way, accepting some
  risks openly, and measuring whether the programme is working.
sheets: [Zero_Trust_Architecture_Cheat_Sheet.md]
resources:
  - {title: "Security pillar, AWS Well-Architected Framework", url: "https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/welcome.html", type: doc, source: AWS}
  - {title: "NIST Cybersecurity Framework", url: "https://www.nist.gov/cyberframework", type: doc, source: NIST}
  - {title: "Zero Trust Architecture, SP 800-207", url: "https://csrc.nist.gov/pubs/sp/800/207/final", type: paper, source: NIST}
opener: >-
  You have a list of forty security problems and time to fix ten. A scanner has marked fifteen of them critical.
  How do you decide?
ideas:
  - id: risk-not-severity
    title: What to fix first
    idea: >-
      How likely is it to be used here, and what would it cost? A critical flaw on an isolated test machine can
      wait. A medium one on the front door may not.
  - id: fix-the-class
    title: Getting more out of one fix
    idea: >-
      Ask what let the problem happen, and fix that. One default setting can close thirty findings and the next
      hundred as well.
  - id: easy-way-secure
    title: Making people want it
    idea: >-
      If the secure way is also the quickest, nobody has to be forced. Build that way, and keep saying no for
      the few things that truly need it.
  - id: owner-decides
    title: Who accepts a risk
    idea: >-
      The person who would answer for the damage. Your job is to make the choice clear, with options, in words
      they use. Write it down with a date to look again.
  - id: measure-outcomes
    title: Knowing whether it works
    idea: >-
      Count what changes risk: how much is covered, how fast you notice and respond, which problems come back.
      Closed tickets only show that people were busy.
  - id: everything-costs
    title: The price of a control
    idea: >-
      Money, time, patience. Each control uses up some of all three. Spend them on what matters, and take away
      controls that no longer earn their place.
checks:
  - q: What is a paved road?
    a: A supported, secure default way to do a common task, made easier than the alternatives so teams choose it without being forced.
  - q: What does it mean to accept a risk?
    a: Someone with the authority to do so decides, knowingly and on record, not to mitigate it for now, usually with a review date.
boss:
  questions:
    - ideas: [risk-not-severity, fix-the-class]
      q: You have a list of forty findings and capacity to fix ten this quarter. How do you choose?
      rubric:
        - Rank by risk, combining likelihood of exploitation with impact, not by scanner severity alone
        - Consider exposure, such as internet reachability and access to sensitive data
        - Prefer fixes that remove a whole class of finding, such as a guardrail, over one-off patches
        - Record what is deferred or accepted, with an owner and a date
      followups:
        - A critical-severity finding sits on an isolated test system. Where does it rank, and why?
    - ideas: [owner-decides]
      q: A product team wants to launch in two weeks and your review found a serious but not critical issue. What do you do?
      rubric:
        - Clarifies the actual risk, including what an attacker could do and how likely it is
        - Looks for a compensating control or reduced scope that allows launch with less risk
        - Puts the decision in front of the person who owns the risk, with options and consequences
        - Agrees a dated plan to fix it and follows up
      followups:
        - When would you refuse to let it launch at all?
    - ideas: [measure-outcomes]
      q: How would you measure whether a cloud security programme is working?
      rubric:
        - Coverage measures, such as share of accounts under guardrails and with logging
        - Outcome measures, such as time to detect and respond, and repeat findings of the same class
        - Hygiene measures, such as long-lived keys remaining, public resources, and unused permissions
        - Avoids vanity metrics such as raw counts of findings closed
      followups:
        - Which single metric would you show the board, and what would it hide?
    - ideas: [easy-way-secure, everything-costs]
      q: >-
        Developers must fill in a four-page security form for every new service. It takes two weeks to be approved, and teams now
        start services without telling you. What do you change?
      rubric:
        - The process costs more than it is worth to teams, so they go round it and you see less than before
        - Offer a template that has logging, login, secrets and network settings built in, and needs no form
        - Keep a human review for the few services that are really risky, picked with a handful of questions
        - Drop questions whose answers never changed a decision, and measure how many services use the template
      followups:
        - A team wants to leave the template. What do you ask them?
    - ideas: [owner-decides, risk-not-severity]
      q: >-
        Tell a chief executive with no technical background, in under a minute, that a system must be replaced. It is old, can no
        longer be patched, and holds customer data. Then say what you would ask them to decide.
      rubric:
        - Says what could happen to the business and to customers, without technical terms
        - Gives an honest idea of how likely it is and why, without scaring
        - Offers two or three options with cost, time and the risk that remains, and a recommendation
        - Asks for a clear decision from the right person, to be recorded, with a date to look at it again
      followups:
        - They say no. What do you do next?
    - ideas: [everything-costs, measure-outcomes, fix-the-class]
      q: >-
        You inherit a security program with 14 tools, 300 open findings and four people who are worn out. What do you do in your
        first two months?
      rubric:
        - Finds out which few risks would really hurt this company before touching any tool
        - Turns off or merges tools whose findings nobody acts on, to win back time and money
        - Groups the findings by cause and fixes the causes with the most and worst findings
        - Picks two or three measures that show risk falling, and protects the team's time
      followups:
        - Which would you switch off first, and how would you defend that if something then went wrong?
---
## There is never enough time

Every security team has more problems than hours. The job is to use the hours where they reduce the most risk, and to be open about what is left.

## What to fix first

Scanners rate **severity**: how bad a flaw is in general. You need **risk**: how bad it is here.

> risk = how likely someone uses it × what it would cost you

Ask of each finding:

- Can an attacker reach it from where they probably are?
- Is it being used in real attacks? CISA keeps a public list of flaws that are.
- What does it open up: data, money, more access?
- What already stands in the way?

| Finding | Severity | Here |
|---|---|---|
| Remote code execution on a test server with no network path | Critical | Can wait |
| An administrator's key, unused for two years | Medium | This week |
| Missing header on a page with no login | Low | Maybe never |

## Fix the class

Thirty open buckets are not thirty problems. They are one: buckets can be made public. Close thirty by hand and there will be more next month. Turn on Block Public Access for the organization and it is over.

Before fixing anything ask **what made this possible?** Then look for a fix that reaches everything:

- a safer default,
- a rule in the cloud that refuses it,
- a library or a template that does it right,
- a service that takes the problem away.

## Paved roads

People go round security when it stands between them and their work. A **paved road** is a way of working that is secure *and* quicker than the alternatives. A template gives a new service its login, logs, secrets and deployment in ten minutes. Teams use it because it saves them a week.

Rules for a good one:

- It solves the team's problem first.
- Leaving it is allowed, and the team then takes on the work it saved them.
- You count how many use it. If few do, it is not good enough yet.

Keep refusing for the few things that must never happen. If you say no to everything, nobody will tell you what they are doing.

## Who decides

Security people rarely own the risk. The person who would answer for the damage does: the head of the product, the chief executive. Your part is to make the choice clear.

1. **What could happen**, in terms of customers, money and time.
2. **How likely**, honestly.
3. **Options**, with their price and what risk is left after each.
4. **What you recommend.**

Then they choose, and it is written down with a name and a date to look again. This is **accepting a risk**. It is a proper decision and not a failure. The failure is a risk that nobody knew they had accepted.

There are times to push hard: when people could be harmed, when the law is clear, or when the person deciding will not carry the consequences.

## What controls cost

| Cost | Example |
|---|---|
| Money | Logging every read of every bucket |
| Time | Two weeks of waiting for approval |
| Attention | The fortieth alert of the day |
| Goodwill | Blocking a release for a small matter |

The last two run out sooner than the first. Remove controls as well as adding them. If a tool's findings have changed nothing for a year, switch it off and say why.

## Is it working?

| Weak measure | Better one |
|---|---|
| Findings closed | Kinds of finding that came back |
| Number of tools | Share of accounts with logging and guardrails |
| Training completed | How many people reported the test phish, and how fast |
| Attacks blocked | Time to notice and time to stop, from exercises and real cases |

Every measure hides something, and people will learn to please it. Use a few, look at them together, and change one when it stops telling you anything.

## A plan you can defend

For a small company with little in place, this order usually holds up:

1. Strong login for everybody, and no permanent keys.
2. Logs that survive, and somebody who looks.
3. A few guardrails for the things that must never happen.
4. Backups that were restored at least once.
5. A rehearsed response.
6. Paved roads, so that new things start out right.

It leaves a lot out. Say so, in writing, along with what would make you change the order.
