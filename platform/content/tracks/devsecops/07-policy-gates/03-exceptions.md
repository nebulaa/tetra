---
title: Expiring exceptions
level: intermediate
needs: [policy-gates.block-or-warn]
summary: |
  Every rule meets a case it does not fit. If there is no good way to ask for an exception, people find a bad one. Make asking easy, record the reason, what protects instead, who accepts the risk and until when. Let exceptions end by
  themselves, and learn from those that keep coming back.
sheets: [Vulnerable_Dependency_Management_Cheat_Sheet.md, CI_CD_Security_Cheat_Sheet.md]
resources:
  - {title: "NIST SP 800-37, risk management framework", url: "https://csrc.nist.gov/pubs/sp/800/37/r2/final", type: paper, source: NIST}
  - {title: "Secure Software Development Framework", url: "https://csrc.nist.gov/pubs/sp/800/218/final", type: paper, source: NIST}
  - {title: "OWASP SAMM, policy and compliance", url: "https://owaspsamm.org/model/governance/policy-and-compliance/", type: doc, source: OWASP}
opener: >-
  A museum forbids touching the exhibits. Then a visitor comes who is blind. What would a good guard do, and what would they write down?
ideas:
  - id: exceptions-will-come
    title: Why there must be a way
    idea: >-
      No rule fits every case. Without an official way, people take a hidden one, and then nobody knows about it.
  - id: what-to-record
    title: What belongs in an exception
    idea: >-
      What exactly it applies to, why, what protects instead, who accepts the risk, and when it ends.
  - id: who-may-accept
    title: Who decides
    idea: >-
      Whoever bears the damage. The security team advises and explains. An engineer cannot accept a risk for the whole company, and neither can a scanner.
  - id: ends-by-itself
    title: How it ends
    idea: >-
      On its date, by itself, with a reminder before. An extension is a new decision. An exception without an end is a rule that nobody wrote down.
  - id: exceptions-teach
    title: What they tell you
    idea: >-
      If many ask for the same one, the rule or the tools are wrong. The list of exceptions is the best feedback you get.
checks:
  - q: What is a compensating control?
    a: Something else that reduces the risk while the rule is not followed, such as limiting who can reach a system that cannot be updated.
  - q: What should happen when an exception reaches its end date?
    a: The rule applies again by itself. Whoever still needs it asks again, with an up-to-date reason.
boss:
  questions:
    - ideas: [what-to-record]
      q: >-
        A team asks for an exception with the words "we need this for the release, just for now". What do you ask before you can decide, and how might the finished entry read?
      rubric:
        - What exactly is excepted, in which system
        - What can happen, and how likely it is there
        - What protects in the meantime
        - Who accepts the risk, and until which date, and what has to be done by then
        - The entry is short and understandable for someone else
      followups:
        - They say that the release is in two hours. What changes?
    - ideas: [who-may-accept]
      q: >-
        An engineer clicks "accept risk" on a flaw through which all customers' data could be read. Why is this not a decision, and who should make it?
      rubric:
        - The engineer does not bear the damage and may not know its size
        - The decision belongs to whoever is responsible for the product and its customers
        - The greater the damage, the higher up it goes, and small things may be decided in the team
        - Security explains the risk in plain words, with alternatives
      followups:
        - The director says yes without reading it. What do you do?
    - ideas: [ends-by-itself]
      q: >-
        You find 230 exceptions. 180 have no end, and the reason is often "see mail". How do you clean this up without breaking half of production?
      rubric:
        - Sorts by possible damage and looks at the most dangerous first
        - Asks the owners, and gives those without an owner a short period
        - All get an end date, spread over time so that not everything ends on one day
        - From now on, the system does not accept any without a date
      followups:
        - An owner simply extends all their 40 by a year. What do you say?
    - ideas: [exceptions-will-come, exceptions-teach]
      q: >-
        Within a month, 25 teams ask for the same exception from the rule that images must be no older than 30 days. What do you conclude?
      rubric:
        - The rule or the tools do not fit reality, and it is not that 25 teams are careless
        - Finds out why, for example since rebuilding is manual work
        - Helps with automatic rebuilding, or changes the period with good reason
        - Does not simply grant 25 exceptions
      followups:
        - And if only one team asked, for the fourth time?
    - move: spot
      ideas: [what-to-record, who-may-accept, ends-by-itself]
      q: >-
        These are four entries from the list of exceptions. Mark what makes an entry worthless or dangerous.
      exhibit:
        title: Exceptions, as of today
        language: yaml
        text: |
          - rule: container must not run as administrator
            applies_to: "*"
            reason: the old PDF service needs it to read fonts
            instead: own network, no access to customer data
            accepted_by: head of product, bookings
            ends: 2027-02-28
          - rule: storage must not be public
            applies_to: bucket press-photos
            reason: photos for journalists, no personal data
            instead: only the folder "released", checked weekly
            accepted_by: head of communications
            ends: 2027-03-31
          - rule: critical flaws repaired in 7 days
            applies_to: payment-gateway, library old-xml
            reason: update breaks the monthly report
            instead: none
            accepted_by: the engineer on duty
            ends: when there is time
      problems:
        - find: 'applies_to: "*"'
          why: >-
            The reason is one old service, and the exception applies to every container in the company. Limit it to that service.
        - find: 'instead: none'
          why: >-
            A critical flaw in the payment system, and nothing protects in the meantime. At least block the way to the affected part, or do not grant it.
        - find: 'accepted_by: the engineer on duty'
          why: >-
            Whoever happens to be on duty cannot accept this risk for the company. It belongs to the person responsible for payments.
        - find: 'ends: when there is time'
          why: >-
            That time never comes. A date, and then the rule applies again.
    - ideas: [exceptions-will-come, ends-by-itself, exceptions-teach]
      q: >-
        Design the way to an exception for a company with 300 engineers. How do they ask, how long does it take, and how do you prevent it from becoming either a rubber stamp or a wall?
      rubric:
        - Asking is easy and in the same place where the rule stopped them
        - Small ones are decided within hours in the team, large ones by those responsible
        - Everything is in one list that a machine reads, so that it ends by itself
        - Looks regularly at numbers and repeats, and changes rules because of them
      followups:
        - After three months, 98 percent have been granted. Is that good or bad?
---

## The hidden way

A rule that knows no exceptions does not have no exceptions. It has **hidden** ones. Somebody copies the service into an account without checks. Somebody writes `# ignore` next to the line. The rule looks perfect, and nobody knows what is really going on.

So make the official way **easier than the hidden one**.

## Five lines

```yaml
- rule: storage must not be public
  applies_to: bucket press-photos          # exactly this, nothing else
  reason: photos for journalists, no personal data
  instead: only the folder "released", checked weekly
  accepted_by: head of communications
  ends: 2027-03-31
```

- **Applies to.** As small as possible. An exception for one service must not hold for all.
- **Reason.** So that somebody else understands it in a year. "See mail" is not a reason.
- **Instead.** What reduces the risk in the meantime. Limited access, a check in front, closer watching. If there is nothing, it should be a hard decision.
- **Accepted by.** A person, with a name or an office.
- **Ends.** A date.

If the list is a **file that the gate reads**, then two problems disappear at once. An exception that is not in the list does not work. And one that has ended does not work any more.

## Who may say yes

A risk can only be accepted by somebody who **bears the damage**.

| If it goes wrong | Decides |
|---|---|
| Annoying for one team | The team |
| Harms a product or its customers | Whoever is responsible for the product |
| Threatens the company | Management |

The **security team** is not in the table. It explains, in plain words, what can happen and what else could be done. If it decides, two things go wrong. Others stop thinking about risks, and everybody sees security as the department that says no.

The person who decides must have **understood** it. One paragraph without technical words is part of the request.

## Ending

"Temporary" is the most durable word in any company. So:

- A reminder comes **two weeks before**.
- On the date, **the rule applies again by itself**.
- An extension is a **new decision**, with an up-to-date reason. At the third one, ask whether this is still an exception.

## Listening

Look at the list once a quarter.

- **Many ask for the same.** Then the rule is wrong, or following it is too hard. Repair that.
- **One asks again and again.** Then they need help and not another extension.
- **Nobody ever asks.** Either the rule is excellent, or there is a hidden way.

People who ask for an exception have done something valuable. They have told you the truth. Treat them well.

## In a review

1. Is asking easier than going round?
2. Is each exception limited to what its reason says?
3. Is there something that protects in the meantime?
4. Did somebody accept the risk who bears the damage?
5. Do they end by themselves, and what do the repeated ones tell us?
