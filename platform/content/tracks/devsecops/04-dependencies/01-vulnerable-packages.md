---
title: Vulnerable packages
level: intermediate
needs: [pipeline-as-target.threat-modeling-ci-cd]
summary: |
  A vulnerable package is an honest mistake by somebody else that you now ship. Find out whether you have the affected version, whether your program uses the affected part, and who can reach it. Then update, or
  protect yourself in another way until you can. Small, regular updates make the urgent one easy.
sheets: [Vulnerable_Dependency_Management_Cheat_Sheet.md, Software_Supply_Chain_Security_Cheat_Sheet.md]
resources:
  - {title: "OSV, an open database of vulnerabilities", url: "https://osv.dev/", type: tool, source: Google}
  - {title: "Known Exploited Vulnerabilities Catalog", url: "https://www.cisa.gov/known-exploited-vulnerabilities-catalog", type: doc, source: CISA}
  - {title: "Concise guide for evaluating open source software", url: "https://best.openssf.org/Concise-Guide-for-Evaluating-Open-Source-Software", type: doc, source: OpenSSF}
opener: >-
  Your software uses thirty packages that you chose. A scanner says that it contains nine hundred. Where do the others come from, and are they your responsibility?
ideas:
  - id: most-are-indirect
    title: Where most packages come from
    idea: >-
      From other packages. You chose thirty, and each brings its own. You ship them all, so you answer for them all.
  - id: affected-used-reachable
    title: Three questions for each alarm
    idea: >-
      Do we have an affected version? Does our program use the affected part? Can an attacker reach it? A yes to all three is urgent. A no should be explained.
  - id: ways-to-fix
    title: What to do when there is no easy update
    idea: >-
      Update the package above it, force a repaired version, switch the affected function off, put a check in front of it, or replace the package. Write down which one is temporary.
  - id: small-steps
    title: How urgent updates become easy
    idea: >-
      Stay close to the newest version with small, regular updates that tests check. Whoever is four years behind does four years of work in one night.
  - id: abandoned
    title: The package without an owner
    idea: >-
      No known flaws can mean that nobody is looking. A package without activity gets no repairs either, and needs a decision before the emergency.
checks:
  - q: What is a transitive dependency?
    a: A package that you did not choose, but that one of your packages needs. It ships with your software all the same.
  - q: Why is the severity score not enough to set the order of repairs?
    a: It says how bad a flaw can be in general. It does not know whether you use the affected part, or whether anybody can reach it.
boss:
  questions:
    - ideas: [affected-used-reachable]
      q: >-
        A scanner reports a critical flaw in a library that reads images. Your service has the library because a package for PDF files needs it. How do you decide in an hour how urgent this is?
      rubric:
        - Checks the exact version, and whether it is in the product or only in a development tool
        - Finds out whether images ever reach that function, and whether they come from users
        - Looks up whether the flaw is already being used in attacks
        - If this cannot be answered in time, treats it as reachable
      followups:
        - It is only used when building. Can you close the alarm?
    - ideas: [ways-to-fix, most-are-indirect]
      q: >-
        The affected package is three levels down. Your direct package has not released an update. Give four options, from best to last resort.
      rubric:
        - Looks for a newer version of the direct package or one between them
        - Forces the repaired version of the affected package, and tests this
        - Switches off or guards the function that uses it
        - Replaces the package, or repairs a copy, and offers the repair to the project
        - Marks what is temporary, with a date
      followups:
        - You forced a version, and it works. What must happen later?
    - ideas: [small-steps]
      q: >-
        A team updates once a year, "so that we only have the trouble once". Convince them otherwise, or explain when they are right.
      rubric:
        - Many changes at once make it hard to find which one breaks something
        - An urgent repair then needs all the skipped steps first
        - Small updates with good tests can largely go in by themselves
        - Admits that without tests frequent updates are risky, so tests come first
      followups:
        - They get fifty suggested updates each week. How do you make this bearable?
    - ideas: [abandoned]
      q: >-
        You find that a small package your login depends on has had no change for five years. Is that a problem? What do you do?
      rubric:
        - It can be finished or abandoned, so looks at open reports, answers and who could still publish
        - A place as sensitive as the login raises the bar
        - Options are to take over the few lines, to replace it, or to help maintain it
        - Notes that an abandoned package can be taken over by a new, unknown maintainer
      followups:
        - It has 40 million downloads a week. Does this calm you?
    - move: spot
      ideas: [affected-used-reachable, ways-to-fix, small-steps]
      q: >-
        A team has worked through its alarms and noted the results. Mark the entries you would send back.
      exhibit:
        title: Notes on vulnerable packages, team bookings
        language: text
        text: |
          1  xml-reader 2.1   Critical. Reads files that patients upload.
                              Updated to 2.4 and deployed on the same day.
          2  yaml-tools 1.0   High. It is an indirect dependency, so not our code.
                              Closed.
          3  test-runner 5.2  High. Only used in tests, not in the image.
                              Will be updated with the next monthly round.
          4  pdf-kit 3.3      Critical. No repaired version yet.
                              Function switched off. Ticket to undo, 1 March.
          5  img-resize 0.9   Medium. Known to be used in attacks at present.
                              Medium, so within 90 days, as the rule says.
      problems:
        - find: 'High. It is an indirect dependency, so not our code.'
          why: >-
            It ships with the product and runs with its rights. Who chose it does not matter to an attacker. Check whether it can be reached.
        - find: 'Medium, so within 90 days, as the rule says.'
          why: >-
            It is already being used in attacks. That weighs more than the score. If the rule does not know this, the rule needs a repair as well.
    - ideas: [most-are-indirect, small-steps, affected-used-reachable]
      q: >-
        Your company has 200 services and 14,000 open alarms on packages. Management wants the number at zero by summer. What do you suggest instead?
      rubric:
        - Begins with those that are used in attacks, reachable from outside and in important services
        - Repairs shared base images and common packages once for many services
        - Sets up small automatic updates, so that the number falls by itself
        - Suggests a better measure than the number, such as the time until urgent flaws are repaired
      followups:
        - A manager says that zero is easier to explain. What do you answer?
---

## Thirty and nine hundred

You added thirty packages. Each needs others, and those need more. In the end, there are nine hundred. The thirty are **direct**, and the rest are **transitive** dependencies.

You did not choose them. But they are in your product, and they run with its rights. An attacker does not ask who invited them.

## When the alarm rings

Somebody finds a flaw in a package. It gets a number, the **CVE**, and a list of affected versions. A tool compares that list with yours, and your alarm rings.

Now ask three questions:

| Question | If no |
|---|---|
| Do we **have** an affected version, and is it in the product? | Update with the next round |
| Do we **use** the affected part? | Less urgent, and write down why |
| Can an attacker **reach** it with their own data? | Less urgent, and write down why |

Three times yes means today. And one thing beats all scores, which is whether the flaw is **already being used in attacks**. The American agency CISA publishes a list of those.

If you cannot find out in time, assume yes. An unnecessary update costs less than a wrong "no".

## Ways to repair

The easiest is to update, test and ship. If that does not work, in this order:

1. **Update the package above it.** Perhaps it already asks for the repaired version.
2. **Force the repaired version.** Package managers can override what others ask for. Test it, since nobody else has tried this combination.
3. **Switch the affected function off**, if you can do without it.
4. **Put a check in front.** Only let through what cannot trigger the flaw. This needs a good understanding of the flaw.
5. **Replace the package**, or repair a copy, and offer your repair to the project.

Numbers two to four are temporary. Give each a ticket and a date. Otherwise the forced version will still be there in four years, and will then be the old, vulnerable one.

## The urgent update is decided long before

Two teams receive the same alarm on Friday.

- Team A is two weeks behind the newest version. The update is one line. Tests run, and it is live after an hour.
- Team B is four years behind. The repaired version needs a new framework, which needs a new language version.

The difference is not Friday. Team A has done a small update every week, **suggested by a tool and checked by tests**.

To keep it bearable, bundle small updates into one weekly change. Let those that are well covered by tests go in with little effort. Spend your attention on the big jumps.

## The quiet package

A package without known flaws looks good. It can also mean that **nobody is looking**. Ask of important ones:

- When did somebody last answer a report?
- How many people can publish a new version?
- If a flaw were found tomorrow, who would repair it?

It is not wrong to use something old and finished. But decide it, and do not discover it.

Before adding a new package, ask whether you need it at all. Ten lines of your own never get taken over.

## In a review

1. How many packages do we ship, and how far behind are we?
2. For each urgent alarm, do we have it, do we use it, can someone reach it?
3. Which temporary solutions are still in place, and since when?
4. Which important package has nobody looking after it?
5. How long did the last urgent update take?
