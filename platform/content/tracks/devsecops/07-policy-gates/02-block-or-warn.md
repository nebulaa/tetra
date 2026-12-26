---
title: Block or warn?
level: advanced
needs: [scanning.triage-and-noise, policy-gates.policy-as-code]
summary: |
  A gate that blocks stops danger and also work. Only block for what is clearly harmful, almost always recognized correctly, and can be repaired by the person who meets it. Warn for the rest, with a date by which the warning becomes a
  block or goes away. Introduce rules in steps, and always have a way for emergencies.
sheets: [CI_CD_Security_Cheat_Sheet.md, Vulnerable_Dependency_Management_Cheat_Sheet.md]
resources:
  - {title: "Pod Security Admission, with enforce, audit and warn", url: "https://kubernetes.io/docs/concepts/security/pod-security-admission/", type: doc, source: Kubernetes}
  - {title: "Available rules for rulesets", url: "https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets", type: doc, source: GitHub}
  - {title: "Accelerate State of DevOps research", url: "https://dora.dev/research/", type: doc, source: DORA}
opener: >-
  A barrier stops cars, and it also stops the ambulance. When would you rather put up a sign, and how do you get the ambulance through?
ideas:
  - id: three-conditions
    title: When a gate may block
    idea: >-
      The harm is clear, the check is almost always right, and the person who is stopped can repair it. If one is missing, a warning is better.
  - id: warnings-end
    title: The fate of a warning
    idea: >-
      A warning without a date turns into wallpaper. Each one becomes a block, gets repaired, or is removed.
  - id: in-steps
    title: How to introduce a rule
    idea: >-
      Watch quietly, then warn, then block for new things, and only then for everything. At each step, look at who would be hit.
  - id: gate-fails-too
    title: When the gate itself is broken
    idea: >-
      Decide beforehand whether a broken check lets everything through or nothing. Close to production, "nothing" is safer, and it needs an emergency way.
  - id: better-than-a-gate
    title: What is better than a gate
    idea: >-
      A safe default. If the template already does it right, nobody has to be stopped.
checks:
  - q: What do "fail open" and "fail closed" mean?
    a: "If the check does not work, failing open lets everything through and failing closed lets nothing through."
  - q: Why does a rule start in a mode that only watches?
    a: To see what it would have stopped, and to repair wrong refusals before they hold up people's work.
boss:
  questions:
    - ideas: [three-conditions]
      q: >-
        Decide for each whether to block or warn, and why. A cloud key in the code, a package with a medium flaw, a missing comment, a database open to the internet, a complicated function.
      rubric:
        - Blocks the key and the open database, since they are clear, recognizable and quickly repaired
        - Warns about the medium flaw, unless it is reachable and used in attacks
        - Drops the comment as a security rule
        - Shows the complicated function as a hint for the reviewer at most
        - Gives reasons with harm, reliability and whether it can be repaired
      followups:
        - The key turns out to be a harmless example. How often may this happen?
    - ideas: [in-steps, warnings-end]
      q: >-
        You want to forbid containers that run as administrator. Today, 70 of 200 services do. Plan the way until the rule applies to all.
      rubric:
        - Counts first who is affected, and talks to the teams with the hardest cases
        - New services must follow it at once, and the old ones get a list and a date
        - Provides a template or a base image that does it right
        - Warns with the date in the message, and then blocks group by group
        - Those that cannot get an exception with an end
      followups:
        - The date arrives, and twelve are left. What do you do?
    - ideas: [gate-fails-too]
      q: >-
        The service that checks signatures before each start is down. Compare what happens if it fails open and if it fails closed, and decide for a hospital's appointment system.
      rubric:
        - Open means that unchecked images can start, and an attacker could cause the failure on purpose
        - Closed means that nothing new starts, not even after a crash, so an outage can grow
        - Decides with reasons, and names what makes the choice bearable, such as several copies of the checking service and an alarm
        - An emergency way with a record for the closed case
      followups:
        - How would you test this before it happens?
    - ideas: [better-than-a-gate, three-conditions]
      q: >-
        For the fifth month in a row, the same rule stops about 30 changes a month. Is the gate working well?
      rubric:
        - It stops them, but the cause remains and costs 30 interruptions a month
        - Asks why people keep running into it, for example because of an old template or a bad default
        - Changes the default or the template, so that the right thing happens by itself
        - Keeps the gate as a safety net, and expects it to become quiet
      followups:
        - After that, the gate stops nothing for a year. Do you remove it?
    - move: spot
      ideas: [three-conditions, warnings-end, gate-fails-too]
      q: >-
        This is the plan for security gates at the company. Mark what will cause trouble, for security or for the people.
      exhibit:
        title: Gates in the release pipeline, draft 3
        language: yaml
        text: |
          gates:
            - rule: secret found in the change
              action: block
              message: "Remove it and replace the secret. Help: /wiki/leaked"
            - rule: any vulnerability, any severity
              action: block
              message: "Vulnerabilities found."
            - rule: storage readable by everyone
              action: block
              message: "Set block_public_access. Websites: /wiki/public"
            - rule: container runs as administrator
              action: warn
              until: "to be decided"
            - rule: infrastructure deleted
              action: ask a second person
          if_check_is_down: allow
          report_if_check_is_down: false
          emergency: two people, logged, reviewed next day
      problems:
        - find: '- rule: any vulnerability, any severity'
          why: >-
            There is always one, often without a repair and without any effect here. This blocks everybody, every day, until someone switches it off.
        - find: 'until: "to be decided"'
          why: >-
            A warning without a date is read for a week and then never again. Set a date and an owner.
        - find: 'report_if_check_is_down: false'
          why: >-
            If the checks fail, everything passes and nobody is told. Whoever wants to get something through only has to break the check.
    - ideas: [in-steps, better-than-a-gate, gate-fails-too]
      q: >-
        You join a company in which all gates are switched off after a bad experience two years ago. How do you win support for the first new one?
      rubric:
        - Finds out what went wrong, and listens to those who suffered
        - Chooses one rule that is right, useful and seldom hits anyone, such as leaked secrets
        - Shows by watching quietly what it would have caught and how rarely it would have been wrong
        - Offers a quick way for exceptions and promises to remove it if it does not help
      followups:
        - It is wrong in the first week, in front of everybody. What do you do?
---

## The barrier and the sign

A gate that blocks is the strongest tool you have. It also stops **work**. If it is wrong, it stops work for nothing, and people remember that for years. Many companies have a gate somewhere that was switched off "for the moment" in 2023.

So blocking must be earned.

## Three conditions

Block only if **all three** are true:

1. **The harm is clear.** Everybody understands why this must not go through.
2. **The check is right**, nearly always.
3. **The person who is stopped can repair it**, now and by themselves.

| Finding | Harm clear | Right | Repairable | |
|---|---|---|---|---|
| Cloud key in the change | Yes | Mostly | Yes | **Block** |
| Database open to the internet | Yes | Yes | Yes | **Block** |
| Medium flaw in a package without a new version | Hardly | Yes | No | Warn |
| "This code looks risky" | Perhaps | Sometimes | Perhaps | Hint |

The row that most companies get wrong is the third. "No package with a flaw may go into production" sounds strict and sensible. There is **always** a package with a flaw.

## Warnings are not harmless

A warning costs nothing today. Then there are twenty of them, in yellow, at each build, and soon nobody sees them.

Every warning needs a **date** and an **owner**. On that date, one of three things happens. It becomes a block, it is repaired, or it is removed.

## In steps

```
watch ──▶ warn ──▶ block new things ──▶ block everything
 2 weeks   1 month     from day X          with a list of exceptions
```

- **Watch.** The rule runs, and only you see the result. How often would it have been wrong?
- **Warn.** With the date, and how to repair it.
- **New things.** Nobody starts something new in the old way. The pile stops growing.
- **Everything.** The last twelve get a conversation, and not a letter.

Kubernetes has this built in. Its standard check for containers knows the modes `audit`, `warn` and `enforce`.

## If the gate breaks

A check is a program, and programs fail. What then?

- **Fail open**: everything passes. Work goes on. An attacker may be able to cause this on purpose.
- **Fail closed**: nothing passes. That is safe, until a crashed service cannot start again.

There is no answer that is always right. A code check in the pull request may fail open, as there are later ones. The last check before production should rather fail closed, with several copies of it running and a way for emergencies. In any case, **somebody has to be told**. A gate that has been silently open for three weeks is worse than none.

## The ambulance

Someday, the gate will block the repair of an outage. Plan the emergency way before that. Two people, everything recorded, a message to everybody, a look the next day. If it is used every week, a gate is wrong.

## Better than any gate

If a rule stops thirty people a month, then thirty people a month did what seemed natural to them. Change what is natural. A template with the right setting, a safe default, a base image without administrator rights.

The best gate is one that has nothing to do.

## In a review

1. Does each blocking rule meet all three conditions?
2. Which warnings have no date?
3. What happens if the check is down, and who hears of it?
4. How does an urgent repair get through?
5. Which rule stops people most often, and could a default replace it?
