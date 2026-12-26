---
title: Judging scanner findings
level: intermediate
needs: [code-review.reading-code-for-risk]
summary: |
  Scanners find patterns, not problems. A finding is a question, and somebody has to answer it. Check whether the code can be reached, whether a stranger controls the data, and
  whether something already protects it. Then say what follows: fix, accept with a reason, or false alarm. Scores for severity describe a flaw in general. Your context
  decides what is urgent. Tune the tool, so that people still believe it.
sheets: [Secure_Code_Review_Cheat_Sheet.md, Vulnerable_Dependency_Management_Cheat_Sheet.md]
resources:
  - {title: "Semgrep, a scanner you can write rules for", url: "https://semgrep.dev/docs/", type: tool, source: Semgrep}
  - {title: "Exploit Prediction Scoring System", url: "https://www.first.org/epss/", type: doc, source: FIRST}
  - {title: "Known Exploited Vulnerabilities Catalog", url: "https://www.cisa.gov/known-exploited-vulnerabilities-catalog", type: doc, source: CISA}
  - {title: "Common Vulnerability Scoring System v4.0", url: "https://www.first.org/cvss/v4-0/", type: doc, source: FIRST}
opener: >-
  A tool marks a line in red: "Critical. Possible SQL injection." The line builds a query from a fixed list of column names. What do you do with the
  finding?
ideas:
  - id: finding-is-a-question
    title: What a finding is
    idea: >-
      A question from a machine that knows patterns and not your application. The answer may be "yes, serious", "yes, but harmless here" or "no".
  - id: reach-control-effect
    title: Three questions for each one
    idea: >-
      Can the code be reached? Can a stranger control the data? What would they gain? If one answer is clearly no, it is not urgent. Show why.
  - id: severity-is-not-priority
    title: What the score tells you
    idea: >-
      How bad the flaw is in general. It does not know whether your system is on the internet or what it holds. Signs that others are already using it count for
      more.
  - id: say-why
    title: How to close one
    idea: >-
      With a reason that somebody else can check, in the place where the tool will find it, and for that one case. "False positive" is not a reason.
  - id: trust-is-spent
    title: What noise costs
    idea: >-
      Belief. After fifty false alarms, nobody reads the fifty-first. Switch weak rules off, block only on strong ones, and report a problem to the person who can fix it.
  - id: what-it-cannot-see
    title: What no finding means
    idea: >-
      That the tool found no pattern it knows. Missing access checks and flawed rules leave no pattern, and those are the ones that hurt most.
checks:
  - q: What is a false negative, and why is it easy to forget?
    a: A real problem that the tool does not report. Nothing shows it, so an empty report feels like safety.
  - q: What do CVSS and EPSS tell you?
    a: CVSS describes how severe a flaw is. EPSS estimates how likely it is to be used in attacks in the next 30 days. Neither knows your system.
boss:
  questions:
    - ideas: [finding-is-a-question, reach-control-effect]
      q: >-
        A scanner reports "Path traversal, high" for a function that reads a file by name. Describe the steps by which you decide what it means.
      rubric:
        - Finds out who calls the function, and whether any of it can be reached from outside
        - Follows the name back to where it came from, and what happens to it on the way
        - Considers what the process may read and what would be shown to the attacker
        - If possible, tries it on a test system, and writes the result down either way
      followups:
        - Today only a nightly job calls it. Do you close the finding?
    - ideas: [severity-is-not-priority]
      q: >-
        Two findings. One is a 9.8 in a library on an internal tool, in a function you do not use. The other is a 6.5 in your public login, and there are reports of attacks. Which comes
        first, and how do you explain that to someone who only sees the numbers?
      rubric:
        - The login first, because it can be reached, is used in attacks and guards something valuable
        - The number describes the flaw in general, and says nothing about the place
        - The other gets a normal update with a date, since functions that are not used today may be tomorrow
        - Explains it with a comparison or a sentence without special words
      followups:
        - A contract demands all criticals within seven days. What do you do about the first one?
    - ideas: [say-why, trust-is-spent]
      q: >-
        Developers mark findings as "won't fix" to get their build through. How do you react, and what do you change?
      rubric:
        - Looks at what they mark, since they may be right and the rule bad
        - Asks for a short reason, which others can see and which ends at some date
        - Blocks only on rules that are nearly always right, and reports the rest without stopping anyone
        - Makes fixing easier than explaining, with an example or an automatic suggestion
      followups:
        - How would you find the dangerous ones among 400 old exceptions?
    - ideas: [what-it-cannot-see]
      q: >-
        Management says "The scan is green, so we are secure." Answer in a way that does not make the scan look worthless.
      rubric:
        - The scan shows that certain known mistakes were not found, which is worth having
        - It does not know the rules of the business, or who may see what
        - Gives an example of a serious flaw that it would never report
        - Suggests what covers the rest, such as reviews, threat models and tests with two accounts
      followups:
        - What would you put next to the green light on their dashboard?
    - move: spot
      ideas: [reach-control-effect, severity-is-not-priority, finding-is-a-question]
      q: >-
        Here are the notes of a colleague who went through the scan. Mark the notes in which the finding was closed too easily.
      exhibit:
        title: Triage notes, acme/bookings
        language: text
        text: |
          #12  SQL injection, sort column. Closed. The column comes from a fixed dictionary, see reports.py line 8.
          #31  Hard-coded password in test_login.py. Closed. It is only used against the database in the test container.
          #58  Secret key in config.old.py. Closed. The file is not used any more.
          #77  Weak hash MD5 in cache_key(). Closed. It only shortens a key and protects nothing.
          #102 Missing authorization on /internal/export. Closed. The path is internal and not linked anywhere.
          #119 Outdated library with denial of service. Open. Update planned for the 14th, owner Priya.
          #140 Server-side request forgery in the logo import. Closed. Only clinic administrators can use it.
          #163 Cross-site scripting in the help page. Closed. The text is part of the code and has no input.
      problems:
        - find: '#58  Secret key in config.old.py. Closed. The file is not used any more.'
          why: >-
            The question is whether the key still works, not whether the file is used. It stays in the history. Cancel it.
        - find: '#102 Missing authorization on /internal/export. Closed. The path is internal and not linked anywhere.'
          why: >-
            A path that is not linked is not protected. If the server answers it, somebody will find it.
        - find: '#140 Server-side request forgery in the logo import. Closed. Only clinic administrators can use it.'
          why: >-
            Each customer has administrators, and one of them may be an attacker or have a stolen account. They are strangers to your internal network.
    - ideas: [trust-is-spent, severity-is-not-priority, finding-is-a-question]
      q: >-
        You are to introduce a code scanner for 80 developers who have had bad experiences with one before. Plan the first three months.
      rubric:
        - Starts with a few reliable rules, tried out on their own code beforehand
        - Reports only on new code, in the pull request, with an explanation and a suggested fix
        - Deals with old findings separately, by a small group, sorted by risk
        - Measures how many reports lead to a change, and removes rules that do not
      followups:
        - When would you let it stop a build?
---

## A machine asks a question

A scanner knows patterns: "a string joined next to a query". It does not know that this string comes from a list of three words in the same file. So a finding is not a problem yet. It is a **question**, and you answer it.

There are more than two answers:

| Answer | What follows |
|---|---|
| Real, and matters | Fix it, now or on a date |
| Real, does not matter here | Fix it cheaply, or accept it with a reason |
| Not real | Close it with a reason, and perhaps improve the rule |
| Do not know | Ask somebody who knows the code |

## Three questions

1. **Can it be reached?** Does anything call this code? From outside? After login?
2. **Can a stranger control it?** Follow the data back. Where does it come from, and who checked it?
3. **What would they get?** Everything, one record, or an error message?

If one answer is clearly no, it is not urgent. But write down **why**, because the answer can change. "Only a nightly job calls this" is true until somebody adds a button.

Be careful with these comforting sentences:

- *"It is internal."* So is everyone who has got inside.
- *"Only administrators can do that."* If each customer has administrators, they are strangers.
- *"It is not linked anywhere."* Neither is a burglar's route.
- *"The file is not used."* The password in it may be.

## Severity and priority

**CVSS** gives a flaw a number from 0 to 10. It answers how bad the flaw is **in general**. It has never seen your system.

Better hints for what comes first:

- **Is it being used?** CISA's list of known exploited vulnerabilities says so for certain. **EPSS** estimates how likely use is within 30 days.
- **Can they reach it?** Public before internal.
- **What is behind it?** Login, money and patient data before the canteen menu.
- **Is the vulnerable part used at all?** Some tools check whether your code ever calls it.

A 6.5 on the public login, with attacks going on, comes before a 9.8 in a function you never call.

## Closing one properly

```python
# nosemgrep: sql-string-concat. `column` comes from SORT above, never from the request.
```

- for **this one** line, not for the whole file or rule,
- with a reason that another person can check,
- where it moves along with the code.

"False positive" tells the next person nothing.

## Trust runs out

Each false alarm costs a little belief. After fifty, the fifty-first is closed unread, and that was the real one.

- Start with **few rules that are nearly always right**. Add more slowly.
- Report **new** problems, in the pull request, to the person who just wrote the line.
- **Stop the build** only for things you would get up at night for.
- Sort the mountain of old findings separately, by risk. Look for **causes**: forty findings are often one helper function.
- Switch off rules that nobody acts on, and say that you did.

A useful measure is: of a hundred reports, how many led to a change?

## Green is not safe

An empty report means that no known pattern was found. What the tool cannot see:

- that clinic A can read clinic B,
- that a refund works twice,
- that the manager's approval can be skipped.

There is no pattern for these, because the code looks perfectly normal. They need people who know what the application is for.

## In a review

1. For each closed finding, could someone else check the reason?
2. Which findings can be reached from the internet?
3. Which rules has nobody acted on for months?
4. Which three helper functions cause most of the findings?
5. What have we done about the things the tool cannot see?
