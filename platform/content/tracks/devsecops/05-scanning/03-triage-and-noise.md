---
title: Scanner noise and triage
level: intermediate
needs: [scanning.kinds-of-scanning]
summary: |
  A scanner that is often wrong teaches people to ignore it, and then it is worse than none. Start with few rules that are almost always right, show only what is new, and explain how to repair it. Decide about each
  report openly, repair the cause of repeated ones, and measure whether anybody acts.
sheets: [Vulnerable_Dependency_Management_Cheat_Sheet.md, CI_CD_Security_Cheat_Sheet.md]
resources:
  - {title: "SARIF support for code scanning", url: "https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/sarif-support-for-code-scanning", type: doc, source: GitHub}
  - {title: "OWASP Benchmark, measures how good scanners are", url: "https://owasp.org/www-project-benchmark/", type: tool, source: OWASP}
  - {title: "Exploit Prediction Scoring System", url: "https://www.first.org/epss/", type: doc, source: FIRST}
opener: >-
  A smoke alarm goes off each time somebody makes toast. After a month, the family has taken out the battery. Who made the mistake?
ideas:
  - id: noise-costs-trust
    title: What a false alarm really costs
    idea: >-
      Not the five minutes, but the trust. After ten wrong ones, nobody reads the eleventh, and that one was right.
  - id: only-what-is-new
    title: How to begin with an old program
    idea: >-
      Record today's findings as a starting point, and only show new ones. People get what they have just written, and the old pile is worked on separately.
  - id: few-good-rules
    title: Which rules to switch on
    idea: >-
      Those that are nearly always right and matter here. Try them quietly first. A rule that is wrong half the time is improved or removed.
  - id: decide-in-the-open
    title: How to close a report
    idea: >-
      Repair it, accept it with a reason, an owner and an end date, or mark it as wrong. Never just make it disappear.
  - id: repair-the-class
    title: What to do with the tenth of its kind
    idea: >-
      Stop repairing one at a time. Change the template, the library or the default, so that the mistake cannot be made any more.
  - id: measure-action
    title: How to see whether it works
    idea: >-
      Not by the number of findings. By the share that gets repaired, how long it takes, and how often people say that a report was wrong.
checks:
  - q: What is a false positive?
    a: A report about something that is not a problem. A false negative is a problem that nobody reported.
  - q: What is a baseline?
    a: A record of the findings that exist today, so that the tool only reports what is added from now on.
boss:
  questions:
    - ideas: [noise-costs-trust, few-good-rules]
      q: >-
        Engineers have stopped reading the scanner's reports. You have one week to win them back. What do you do?
      rubric:
        - Looks with them at a sample, and counts how many were right and useful
        - Switches off the rules that are often wrong or do not matter here
        - Leaves a few strong ones, with an explanation and an example of the repair
        - Offers a simple way to report a wrong finding, and answers it
      followups:
        - A rule that you switched off would have found something real. How do you deal with this?
    - ideas: [only-what-is-new]
      q: >-
        An old program has 2,000 findings. Explain to a worried manager why you only show new ones to the engineers, and what happens to the 2,000.
      rubric:
        - New ones are cheap to repair, and the pile stops growing
        - Nobody can work through 2,000 at once, and trying it stops everything else
        - The old ones are sorted, and the reachable serious ones are repaired first
        - The rest is worked on by class or when the code is touched, and it remains visible
      followups:
        - How long may the pile exist?
    - ideas: [decide-in-the-open]
      q: >-
        An engineer wants to mark a report as "will not fix". What must be recorded so that the decision still makes sense in a year, and when do you refuse?
      rubric:
        - The reason, what protects instead, who decided, and until when
        - Applies to this place only, and not to the whole rule
        - Someone other than the author looks at important ones
        - Refuses if it is reachable and serious and the only reason is lack of time
      followups:
        - The end date arrives and nobody reacts. What should happen by itself?
    - ideas: [repair-the-class]
      q: >-
        For the fifteenth time this quarter, the scanner finds a query built by joining text. What do you do now that you did not do the first fourteen times?
      rubric:
        - Asks why people keep writing it, for example since the safe way is awkward or there is an old example to copy
        - Offers a simple safe function, and changes the examples and templates
        - Repairs the remaining places in one go
        - Then makes the rule strict, as there is no reason left to do it
      followups:
        - How do you show that this was more worthwhile than fifteen repairs?
    - move: spot
      ideas: [few-good-rules, decide-in-the-open, measure-action, only-what-is-new]
      q: >-
        This is a proposal for introducing the new scanner. Mark what will lead to a muted channel.
      exhibit:
        title: Introducing the code scanner, draft
        language: text
        text: |
          Week 1   Run it on two teams' code, without showing results.
                   Look at 50 findings together with an engineer.
          Week 2   Switch on all 1,400 rules, so that we miss nothing.
          Week 3   Show findings in the pull request, on the changed lines.
                   Each has a link to an example of the repair.
          Week 4   Post all findings of all repositories in one channel.
          Closing  Engineers may close a finding with one click.
          Existing findings are recorded and handled separately.
          Success  We count the findings. More findings mean a better tool.
      problems:
        - find: 'Switch on all 1,400 rules, so that we miss nothing.'
          why: >-
            Most will not matter here or be wrong, and the few good ones drown. Choose with what week 1 has shown.
        - find: 'Post all findings of all repositories in one channel.'
          why: >-
            Everybody gets everybody else's reports, so no one feels meant. Send each to the team that owns the code.
        - find: 'Engineers may close a finding with one click.'
          why: >-
            Then nobody knows later why. Ask for a reason, and an end date if it is an exception.
        - find: 'We count the findings. More findings mean a better tool.'
          why: >-
            This rewards noise. Count how many get repaired, how quickly, and how many were wrong.
    - ideas: [measure-action, noise-costs-trust, repair-the-class]
      q: >-
        A director wants one number each month to show that the scanners were worth the money. Which do you give, which do you refuse, and why?
      rubric:
        - Refuses the number of findings, which rises with more noise and falls when the tool is switched off
        - Offers for example the time until serious ones are repaired, or the share that was repaired
        - Adds how often engineers called a report wrong
        - Says openly what the number does not show, such as mistakes that no tool finds
      followups:
        - Teams are now compared by this number. What will happen?
---

## The battery

If an alarm often rings for nothing, people take out the battery. They are not careless. They have learned something, namely that the alarm is usually wrong. **A noisy tool trains people to ignore it.** Then it is worse than none, since everybody believes that somebody is watching.

So the scarce thing in scanning is not computing time. It is **attention**.

## Beginning with an old program

The first run on an old program finds thousands. If you now block everything, nobody can work. If you show everything, nobody reads.

1. **Record** what is there today. This is the **baseline**.
2. **Show only what is new**, in the pull request, on the lines that were changed.
3. **Work on the pile separately.** The serious ones that can be reached first, the rest by class.

The pile stops growing from the first day. That alone is worth a lot.

## Few good rules

Try a rule quietly, on real code, before anybody sees it. Look at twenty results:

| Right | What to do |
|---|---|
| 19 of 20 | Show it. Later, it may block |
| 14 of 20 | Improve it. Show it as a hint at most |
| 5 of 20 | Switch it off |

You will hear "but then we might miss something". True. And with 1,400 rules, you miss everything.

A report that helps says **what** can happen, **where**, and **how to repair it**, with an example. "CWE-89, high" is not a report. It is a riddle.

## Three ways to close one

- **Repaired.**
- **Accepted**, with a reason, a name and an **end date**. For this place, not for the whole rule.
- **Wrong**, with a note, so that the rule can be improved.

A fourth way is popular, which is to make it disappear. A comment in the code without a reason, a click, `|| true` at the end of the line. Forbid that one kindly, by making the other three easy.

## The tenth of its kind

If the same mistake comes for the tenth time, it is not the tenth person's fault. Something makes the wrong way easier than the right one. An old example, a missing function, a bad default.

Repair **that**. Give people a function that builds queries safely. Change the template. Then clean up the old places in one go, and make the rule strict.

The best result of a scanner is that you can switch a rule off, because nobody **can** make that mistake any more.

## What to measure

| Tempting | Better |
|---|---|
| Number of findings | How many are repaired |
| Number of tools | How long serious ones stay open |
| Days without an alarm | How often people say "this was wrong" |

Every number is played with as soon as somebody is judged by it. So use it to ask questions, and not to hand out prizes.

## In a review

1. Of the last twenty reports, how many were right?
2. Does each one reach a person who can act?
3. Can people see how to repair it?
4. Which accepted ones have passed their date?
5. Which kind keeps coming back, and why?
