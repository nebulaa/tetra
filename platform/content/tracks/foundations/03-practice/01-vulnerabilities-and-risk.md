---
title: Vulnerabilities and risk
level: beginner
needs: [basics.shared-language]
summary: |
  A vulnerability is a weakness, a threat is who or what might use it, and risk weighs how likely
  that is against how much harm follows. Public flaws get a CVE number and often a CVSS severity
  score. Severity describes the flaw, not your situation. Exposure, evidence of exploitation and
  what is at stake decide what to fix first.
sheets: [Vulnerable_Dependency_Management_Cheat_Sheet.md, Vulnerability_Disclosure_Cheat_Sheet.md]
resources:
  - {title: "About the CVE program", url: "https://www.cve.org/About/Overview", type: doc, source: CVE}
  - {title: "CVSS v4.0 specification", url: "https://www.first.org/cvss/v4.0/specification-document", type: doc, source: FIRST}
  - {title: "Known Exploited Vulnerabilities catalog", url: "https://www.cisa.gov/known-exploited-vulnerabilities-catalog", type: tool, source: CISA}
  - {title: "Exploit Prediction Scoring System", url: "https://www.first.org/epss/", type: doc, source: FIRST}
opener: >-
  Two flaws need fixing, one scored 9.8 on an internal test server and one scored 6.5 on your public login page.
  Which do you take first?
ideas:
  - id: words
    title: Three words that get mixed up
    idea: >-
      A vulnerability is a weakness, a threat is someone or something that could use it, and risk combines the
      likelihood of that with the harm it would do.
  - id: cve-cvss
    title: Names and scores for public flaws
    idea: >-
      A CVE identifies a publicly known flaw. CVSS scores how severe the flaw is in general, not how much it
      endangers your system.
  - id: prioritise
    title: What to fix first
    idea: >-
      Weigh exposure, whether it is being exploited, what the system holds and what already stands in the way.
  - id: treatment
    title: Ways to deal with it
    idea: >-
      Patch, reduce the exposure with another control, remove the component, or have an owner accept the risk
      for a stated time.
  - id: disclosure
    title: Telling the owner
    idea: >-
      A flaw found in someone else's system is reported through their disclosure process. Test only what you
      have permission to test.
checks:
  - q: What is the difference between a vulnerability and a risk?
    a: A vulnerability is a weakness. A risk is the chance of harm from it, weighed with how bad the harm would be.
  - q: What does a CVSS base score leave out?
    a: Your own situation, such as whether the system is exposed and what it holds.
  - q: What does the CISA KEV catalog list?
    a: Vulnerabilities with evidence that they have been exploited.
boss:
  questions:
    - ideas: [words, prioritise]
      q: Explain vulnerability, threat and risk using an unlocked server room.
      rubric:
        - The unlocked door is the vulnerability
        - A person who might walk in and take or damage something is the threat
        - Risk is how likely that is and how much harm it would do
      followups:
        - What would lower the risk without locking the door?
    - ideas: [cve-cvss, prioritise]
      q: >-
        A manager wants every finding above CVSS 9 fixed within a day and ignores the rest. What is wrong with
        that rule?
      rubric:
        - CVSS measures severity of the flaw, not risk to this system
        - A lower score on an exposed or actively exploited flaw can matter more
        - Use exposure, exploitation evidence and asset value alongside the score
      followups:
        - What would you propose instead, in two sentences?
    - ideas: [treatment, disclosure]
      q: >-
        A library you depend on has a serious flaw and no fix yet. What are your options?
      rubric:
        - Reduce exposure with another control, such as disabling the feature or filtering input
        - Replace or remove the library
        - Have an owner accept the risk for a limited time and check again
      followups:
        - You found the flaw yourself. What do you do with it?
---
## Words

- **Vulnerability**: a weakness, such as a missing authorization check.
- **Threat**: who or what could use it.
- **Exploit**: the method of using it.
- **Risk**: likelihood and impact together.

## Names and scores

A **CVE** number identifies one publicly known flaw, so everyone means the same thing. **CVSS** gives it a severity from 0 to 10 based on properties such as whether it can be reached over a network and whether it needs a login. A **base score** knows nothing about your environment.

## Choosing what to fix

Ask, in order: Can an attacker reach it? Is it being exploited (the CISA **KEV** catalog), or likely to be (**EPSS**)? What would they get? What already stands in the way?

## Dealing with it

Patch when you can. When you cannot, narrow who can reach it, turn the feature off, or add detection. Accepting a risk needs a named owner and a date to look again.

## Reporting what you find

Testing systems without permission is illegal in many places, whatever the intent. Use the owner's vulnerability disclosure policy or bug bounty rules, and give them time to fix before saying more.
