---
title: Safe deployment
level: intermediate
needs: [build-integrity.registries]
summary: |
  Small changes that reach a few users first and can be taken back quickly make both faults and attacks smaller. Approve exactly what will run, watch the first minutes, and practise going back. Remember that going back can also bring
  back an old hole, and that data does not go back with the program.
sheets: [CI_CD_Security_Cheat_Sheet.md, Infrastructure_as_Code_Security_Cheat_Sheet.md]
resources:
  - {title: "Canarying releases", url: "https://sre.google/workbook/canarying-releases/", type: doc, source: Google}
  - {title: "Deployment circuit breaker in Amazon ECS", url: "https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-circuit-breaker.html", type: doc, source: AWS}
  - {title: "Deployments and environments", url: "https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments", type: doc, source: GitHub}
opener: >-
  Miners used to take a canary underground. If it fell off its perch, they got out. What would be a canary for a new version of your program, and what would "falling off the perch" look like?
ideas:
  - id: small-and-few-first
    title: The first protection
    idea: >-
      Small changes, to a few users first. Then a fault hits one in a hundred and not everybody, and it is clear which change caused it.
  - id: approve-what-runs
    title: What an approval is worth
    idea: >-
      Only as much as it is tied to something exact. Approve this digest, with this configuration. The person who approves should be another one than the author.
  - id: signs-decide
    title: When to go on and when to stop
    idea: >-
      Fix before the start which signs stop it, such as errors, failed logins or refused access. Then a machine can decide, at night too.
  - id: way-back
    title: What going back needs
    idea: >-
      The old version must still exist, the way must be known and practised, and it must take minutes. An untested way back is a hope.
  - id: back-has-a-price
    title: The dangers of going back
    idea: >-
      An old version can have an old hole, and it may not understand the new data. An attacker can also want you to go back.
checks:
  - q: What is a canary deployment?
    a: A new version first gets a small part of the users or requests for a limited time. If the signs are good, the rest follow.
  - q: What is a blue/green deployment?
    a: The new version is built up complete next to the old one. Then traffic is switched over, and can be switched back quickly.
boss:
  questions:
    - ideas: [small-and-few-first, signs-decide]
      q: >-
        Plan the first hour of a new version of a login service with a million users. Who gets it when, what do you watch, and what stops it?
      rubric:
        - Begins with own staff or a small share, and then grows in steps with waiting times
        - Watches errors and duration, and also logins that fail and those that suddenly succeed too often
        - Fixes limits before the start, at which it goes back by itself
        - Compares with the old version at the same time, and not with yesterday
      followups:
        - All numbers look good, and yet the change lets people in with any password. Which sign would have shown it?
    - ideas: [approve-what-runs]
      q: >-
        For production, somebody has to press "approve". It is pressed 40 times a day, usually within ten seconds. What is this approval worth, and how would you change it?
      rubric:
        - Little, since nobody can check anything in ten seconds
        - Shows what matters, such as what changed, from which commit, and whether anything is unusual
        - Lets ordinary, well-tested changes through automatically, and asks people only about unusual or sensitive ones
        - Prevents people from approving their own change, and ties the approval to the exact content
      followups:
        - An auditor insists on a person for each change. How do you satisfy both?
    - ideas: [way-back, back-has-a-price]
      q: >-
        "If anything goes wrong, we just go back." Name four things that can make this sentence untrue.
      rubric:
        - The old image has been deleted or no longer starts
        - The database has been changed, and the old program does not understand it
        - The old version has a hole that has become known since then
        - Nobody has practised it, or the person with the right to do it cannot be reached
        - Keys or settings have been replaced in the meantime
      followups:
        - How do you change a database so that both versions can live with it?
    - ideas: [back-has-a-price, signs-decide]
      q: >-
        Your deployment goes back by itself if errors rise. Think like an attacker. How could you use this, and what would you do about it as a defender?
      rubric:
        - Causes errors on purpose, for example with masses of broken requests, right after a security repair
        - The system goes back to the version with the hole
        - Measures signs that outsiders cannot influence easily, and compares both versions
        - Keeps a lowest permitted version, to which the system does not go back
      followups:
        - Who should be told when a repair is taken back automatically?
    - move: spot
      ideas: [small-and-few-first, approve-what-runs, way-back]
      q: >-
        Mark the steps in this deployment procedure that will hurt on a bad day.
      exhibit:
        title: How bookings goes to production
        language: yaml
        text: |
          build:
            result: image by digest, signed
          approve:
            who: anyone in the team, the author included
            sees: changed files, test results
          deploy:
            first: 5 percent of requests, 15 minutes
            stop_if: errors twice as high as in the old version
            then: everything
          database:
            changes: run first, may delete columns
          old_images:
            keep: the last 1
          going_back:
            how: one command, documented
            last_practised: "2024-02"
      problems:
        - find: 'who: anyone in the team, the author included'
          why: >-
            One person, or one stolen account, can bring a change to production alone. The author's approval should not count.
        - find: 'changes: run first, may delete columns'
          why: >-
            The old version still runs for 95 percent of requests and needs these columns. And after that, there is no way back. Add first, and delete some releases later.
        - find: 'last_practised: "2024-02"'
          why: >-
            Nobody knows whether it still works. Practise it regularly, or let every tenth normal deployment go back once.
    - ideas: [approve-what-runs, small-and-few-first, way-back]
      q: >-
        An urgent security repair is ready. Your normal way takes four hours, with steps and waiting times. What do you shorten, and what do you never leave out?
      rubric:
        - Shortens waiting times and the size of steps, and moves the approval to the front of the queue
        - Never leaves out a second person, the build in the pipeline, and a first small step
        - Watches more closely, with the author present
        - Has practised this quick way before, and looks at it afterwards
      followups:
        - Somebody suggests repairing it directly on the server. When would you agree?
---

## The bird

Miners took a canary along because it reacted to bad air before people did. A **canary deployment** does the same. The new version first gets a small part of the requests, for a limited time. If the bird falls off its perch, only a few were hit, and you turn round.

| Way | How it works | Good for |
|---|---|---|
| **All at once** | Old off, new on | Nothing important |
| **Rolling** | Copies are replaced one after another | The usual case |
| **Blue/green** | New one complete beside the old, then switch | Going back quickly |
| **Canary** | 1 percent, 10 percent, everybody | Finding out in time |

This is also **security**. A harmful change or a broken permission check hits one in a hundred. And if you deploy ten small changes and not one large one, it is clear which one it was.

## Approving

An approval for production is only worth something if

- it is given by **somebody else** than the author,
- the person **sees** what has changed,
- it is valid for **exactly this content**, the digest and the settings.

If people press "approve" forty times a day, they approve in their sleep. Let ordinary changes go through without a person, provided that a review, tests and a canary are in place. Ask people for the unusual ones, such as changes to permissions, networks, or the login.

## Falling off the perch

Decide **before** the start what bad looks like:

- more errors than the old version **at the same time**,
- slower answers,
- **logins** that fail more often, or suddenly almost never,
- access that is refused more often, or never any more.

The last two are the ones people forget. If a permission check breaks, nobody complains. Everything works for everybody. **A number that improves too much is also a sign.**

With fixed limits, a machine can stop it. Many platforms can do this by themselves.

## The way back

"We'll just go back" is true only if

1. the **old version** is still there,
2. **somebody can do it**, at night too,
3. it has been **practised**,
4. the **data** plays along.

The fourth one breaks most plans. The program goes back. The database does not. So change it in small steps that both versions can live with:

```
release 1   add the new column
release 2   write to both
release 3   read the new one
release 9   delete the old one
```

## When going back is wrong

The old version may have **the hole that you have just closed**. Then going back means opening it again, while everybody can read in your repair where it was. Weigh both kinds of damage, and look for a third way, for example switching off one function.

And think of the attacker. If your system goes back by itself when errors rise, somebody can **cause errors**. Set a lowest version below which it never goes.

It helps to send security repairs **alone**. Then nobody has to take one back because of a new button colour.

## In a review

1. How many users does a bad change hit, in the first ten minutes?
2. Can one person alone bring something to production?
3. Which signs stop it, and who set the limits?
4. When did we last go back, on purpose?
5. What is the lowest version we may go back to?
