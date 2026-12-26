---
title: Types of scanners
level: beginner
needs: [pipeline-as-target.source-control]
summary: |
  Some tools read your code, some attack the running program, some compare your packages with lists of known flaws, and some look for secrets. Each sees something the others cannot, and none understands what your
  program is meant to do. A scanner is also a program with access to your code, so it needs protection itself.
sheets: [Software_Supply_Chain_Security_Cheat_Sheet.md, CI_CD_Security_Cheat_Sheet.md]
resources:
  - {title: "About code scanning with CodeQL", url: "https://docs.github.com/en/code-security/concepts/code-scanning/codeql/about-code-scanning-with-codeql", type: doc, source: GitHub}
  - {title: "ZAP baseline scan", url: "https://www.zaproxy.org/docs/docker/baseline-scan/", type: tool, source: ZAP}
  - {title: "Semgrep documentation", url: "https://docs.semgrep.dev/", type: tool, source: Semgrep}
opener: >-
  To check a house, one inspector reads the plans, and another walks round it at night and tries every window. What will each of them miss?
ideas:
  - id: reads-the-code
    title: Tools that read code
    idea: >-
      SAST tools read the source without running it. They see every line, also rarely used ones, and can follow data from input to a dangerous place. They do not know how the program is really set up.
  - id: attacks-the-program
    title: Tools that try the running program
    idea: >-
      DAST tools send requests to a running copy. What they find is real. They only see pages that they reach, and cannot say which line is to blame.
  - id: compares-with-lists
    title: Tools that know packages
    idea: >-
      SCA tools compare your packages with lists of known flaws. They are reliable about versions, and do not know whether you use the affected part.
  - id: blind-spots
    title: What no scanner finds
    idea: >-
      Whether something is allowed. "Any patient can read any other patient's booking" is correct code and works perfectly. Only somebody who knows the rules can see that.
  - id: right-moment
    title: Where to place them
    idea: >-
      Quick ones at every change, slow ones at night. The sooner the person who wrote it hears of it, the cheaper the repair.
  - id: scanner-is-a-target
    title: Who watches the scanner
    idea: >-
      It reads all code and often runs with secrets. Popular scanners have been attacked themselves. Fix its version, and give it few rights, like any outside program.
checks:
  - q: What is the difference between SAST and DAST?
    a: SAST reads the code without running it. DAST sends requests to a running program and looks at the answers.
  - q: Which type of tool finds a vulnerable version of a library?
    a: SCA, software composition analysis. It compares the packages you use with lists of known flaws.
boss:
  questions:
    - ideas: [reads-the-code, attacks-the-program]
      q: >-
        A search page has an SQL injection. Explain how a tool that reads code finds it, how one that attacks the program finds it, and when each would miss it.
      rubric:
        - The first follows the input from the request to the query, and misses it if the way is too tangled or the language is not supported
        - The second sends special characters and looks at answers or timing, and misses it if it does not get to the page, for example without signing in
        - The first names the line, the second shows that it is real
        - Together they cover more, and neither covers all
      followups:
        - Which would you introduce first in a small team?
    - ideas: [blind-spots]
      q: >-
        All scanners are green, and a week later a customer reads another customer's invoices. The manager wants to buy a better scanner. What do you say?
      rubric:
        - The tool cannot know who should be allowed to see which invoice
        - The code is correct in itself, and a rule is missing
        - Suggests tests with two customers, a central check, and a person who reviews such changes
        - Scanners stay useful for what they can see
      followups:
        - Newer tools use AI models to understand code. Does this change your answer?
    - ideas: [right-moment, compares-with-lists]
      q: >-
        Place these where they belong, with a reason for each, a search for secrets, a comparison of packages, a code scanner that needs 40 minutes, and an attack on the test system.
      rubric:
        - Secrets before pushing and again in the pull request, since every minute later is dearer
        - Packages in the pull request, and every day for released versions too, since new flaws appear without a change
        - The slow scanner at night for everything, or for the changed part in the pull request
        - The attack regularly on a test system, never unannounced on production
      followups:
        - The pull request now takes twelve minutes longer. What do you do?
    - ideas: [scanner-is-a-target]
      q: >-
        Your security scanner's newest version turns out to be harmful. Why is this worse than the same problem in another tool, and what would limit it?
      rubric:
        - It runs in all pipelines, often automatically with the newest version
        - It sees all the source, and often gets tokens and cloud access to do its work
        - People trust it because it is for security
        - A fixed version, a waiting time, and a job with reading rights only and without other secrets limit it
      followups:
        - How would you find out which runs used that version?
    - move: spot
      ideas: [right-moment, scanner-is-a-target, compares-with-lists]
      q: >-
        This is how the scanners are built into the pipeline. Mark what makes them dangerous or useless.
      exhibit:
        title: Scan workflow, acme/platform
        language: yaml
        text: |
          name: scan
          on:
            push:
              branches: [main]
          permissions:
            contents: read
          jobs:
            packages:
              runs-on: ubuntu-latest
              env:
                AWS_ROLE: arn:aws:iam::111122223333:role/administrator
              permissions:
                contents: read
                id-token: write
              steps:
                - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683
                - run: docker run --rm -v "$PWD:/src" scanner/scanner:latest /src
            code:
              runs-on: ubuntu-latest
              steps:
                - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683
                - run: ./tools/code-scan --config rules.yml || true
      problems:
        - find: 'AWS_ROLE: arn:aws:iam::111122223333:role/administrator'
          why: >-
            Comparing packages needs no cloud access at all, and certainly no administrator. If the scanner is ever harmful, it owns the account.
        - find: '- run: docker run --rm -v "$PWD:/src" scanner/scanner:latest /src'
          why: >-
            Whatever is newest runs, with all the code and a way into the cloud. Name the version by its digest.
        - find: '- run: ./tools/code-scan --config rules.yml || true'
          why: >-
            The end of the line turns every result into a success, even if the tool crashes. Nobody will ever hear from it. Warn openly or remove it.
    - ideas: [reads-the-code, attacks-the-program, compares-with-lists, blind-spots]
      q: >-
        A sales person promises that their platform "covers all of application security in one tool". Which five questions do you ask?
      rubric:
        - Which languages and frameworks of ours does it really understand?
        - How many of its reports were wrong with our code, tried on a project with known flaws?
        - What does it not find?
        - Which access does it need, and where does our code go?
        - How do results reach the person who can repair them?
      followups:
        - They will not let you try it first. What does this tell you?
---

## Reading the plans, rattling the windows

| Kind | Looks at | Finds well | Does not see |
|---|---|---|---|
| **SAST** | The source code | Injection, dangerous functions | How it is set up and run |
| **DAST** | The running program | Real holes, missing headers | Pages it does not reach, the line to blame |
| **SCA** | The list of packages | Known flaws in known versions | Whether you use the affected part |
| **Secrets** | Code and its history | Keys in well-known formats | Your home-made password |
| **IaC** | Infrastructure code | Open storage, wide rights | What somebody changed by hand |

The last kind gets a topic of its own.

### SAST, reading

**Static** application security testing reads the program without running it. Simple tools look for patterns, such as a call to `eval`. Better ones **follow the data**, from the request to the place where it becomes dangerous. They see every line, even the one that only runs in leap years. They guess at the rest, and guess wrong at times.

### DAST, trying

**Dynamic** testing sends requests to a running copy and looks at what happens. What it finds is usually real. But it is a visitor. If it cannot sign in, it has tested the front page.

Mind the difference between **looking** and **attacking**. ZAP's baseline scan, for example, only visits pages and reads the answers. The full scan really attacks, and can fill your database with rubbish or change data. Only point it at a system that is yours and that may break.

### SCA, comparing

Software **composition** analysis knows which versions have which flaws. This is the most reliable kind, and also the noisiest, since it does not know what you use.

Run it **every day**, even without a change. Your program stays the same, and overnight one of its packages has become vulnerable.

## What no scanner knows

```python
@app.get("/invoices/{id}")
def invoice(id):
    return db.get(Invoice, id)      # whose invoice?
```

No dangerous function, no injection, no old package. Everything is green. And every customer can read every invoice.

The tool does not know the **rule** that is missing. Permission and logic mistakes are found by people who know what should be allowed, and by tests that they write. Newer tools with AI models can sometimes guess such a rule. They are worth trying, and their guesses need checking.

## The right moment

| When | What |
|---|---|
| While writing | Quick hints in the editor |
| Before pushing | Secrets |
| Pull request | Changed code, new packages, infrastructure. A few minutes |
| Every night | Everything, thoroughly, and all released versions |
| Now and then | The attack on the test system, and people |

A report within minutes goes to somebody who still has the code in their head. The same report after three weeks is archaeology.

## The scanner is a program too

It reads all your code, runs everywhere, and people trust it. An attractive target. In March 2026, attackers published harmful versions of **Trivy**, a widely used scanner. The way in had been a workflow with `pull_request_target`, the mistake from the module on poisoned pipelines.

So treat a scanner like any outside program. A **fixed version**, a few days of **waiting**, and a job with **reading rights** and nothing else.

## In a review

1. Which of the five kinds do we have, and what does nobody look at?
2. Does a report reach the person who can repair it, and how fast?
3. Does the tool really run, or does it fail silently?
4. What could the scanner itself do, if it were harmful?
5. Who looks for the mistakes no tool can see?
