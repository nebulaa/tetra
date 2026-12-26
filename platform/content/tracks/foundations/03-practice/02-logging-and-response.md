---
title: Logging and incident response
level: beginner
needs: [practice.vulnerabilities-and-risk]
summary: |
  Prevention fails sometimes, so you need to see what happened and act on it. Useful logs say who
  did what, to what, when and from where, without holding secrets. Alerts should point at things
  somebody will act on. In an incident you contain the damage, keep the evidence, remove the
  cause, recover and then learn from it.
sheets: [Logging_Cheat_Sheet.md, Logging_Vocabulary_Cheat_Sheet.md]
resources:
  - {title: "Incident response recommendations (SP 800-61 Rev. 3)", url: "https://csrc.nist.gov/pubs/sp/800/61/r3/final", type: doc, source: NIST}
  - {title: "MITRE ATT&CK", url: "https://attack.mitre.org/", type: doc, source: MITRE}
opener: >-
  A customer says someone else has been using their account. What would you need to have recorded to find out
  what happened?
ideas:
  - id: what-to-log
    title: What makes a record useful
    idea: >-
      Record sign-ins, permission failures and changes to important data with who, what, when and from where.
      Never record passwords or tokens.
  - id: protect-logs
    title: Evidence has to survive
    idea: >-
      Send logs away from the system that made them, limit who can change them and keep them long enough,
      because intrusions are often found late.
  - id: alerts
    title: When to wake someone
    idea: >-
      Alert on events that need action. Too many false alarms teach people to ignore the real one.
  - id: respond
    title: The order of work
    idea: >-
      Confirm and scope, contain, remove the cause, recover and tell those who need to know, keeping notes and
      evidence throughout.
  - id: learn
    title: After it is over
    idea: >-
      Review without blame, find why it was possible and why it took so long to see, and give each fix an owner.
checks:
  - q: What should never appear in a log?
    a: Passwords, session tokens, API keys and similar secrets, and personal data that is not needed.
  - q: Why ship logs to a separate system?
    a: An attacker who controls a machine can otherwise delete or edit the record of what they did.
  - q: What is containment?
    a: Limiting further damage, for example by revoking a credential or isolating a machine.
boss:
  questions:
    - ideas: [what-to-log, protect-logs]
      q: >-
        Design the logging for a sign-in endpoint. What do you record, what do you leave out and where does it go?
      rubric:
        - Records time, account, source address and whether it succeeded
        - Leaves out passwords and tokens
        - Sends logs to a separate store with limited write and delete access
        - Keeps them long enough to investigate late discoveries
      followups:
        - A username field sometimes contains a password typed by mistake. What then?
    - ideas: [alerts, what-to-log]
      q: >-
        A team gets 500 security alerts a day and has stopped reading them. What would you change?
      rubric:
        - Keep alerts only for events that need someone to act
        - Tune or group noisy rules and review the rest as reports
        - Give each alert an owner and a first step
      followups:
        - Name one sign-in pattern that is worth an alert.
    - ideas: [respond, learn]
      q: >-
        A server is found running software nobody installed. Someone suggests deleting it and rebuilding at once.
        What would you do?
      rubric:
        - Contain it first, for example by cutting its network access
        - Keep evidence such as a disk image and logs before rebuilding
        - Find how the attacker got in and whether they reached anything else
        - Rebuild from a clean source, rotate its credentials and review afterwards
      followups:
        - What happens if you rebuild without finding the way in?
---
## Records worth having

For security events keep **who** (account or identity), **what** (action and result), **which** (the object), **when** (with time zone) and **where from**.

```
2026-03-02T09:14:07Z user=4821 action=login result=fail source=203.0.113.7
```

Leave secrets out. Encode untrusted values, so input cannot forge extra log lines.

## Keeping them

Ship logs off the machine, restrict changes and set how long they are kept. A record the attacker can edit proves little.

## Alerts

Good first alerts: many failed sign-ins followed by a success, a new administrator, logging being switched off, a credential used from somewhere unusual.

## When something happens

1. Confirm it is real and find out how far it goes.
2. Contain: revoke credentials, isolate machines.
3. Keep evidence before you clean up.
4. Remove the cause and recover from a known good state.
5. Tell the people who must be told. Some laws set deadlines.
6. Review without blame and follow the actions through.
