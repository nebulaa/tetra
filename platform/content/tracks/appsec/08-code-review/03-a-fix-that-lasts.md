---
title: Fixing the root cause
level: advanced
needs: [code-review.judging-findings]
summary: |
  Closing the hole that was reported is the start. Understand the cause, fix it where all uses pass, and prove it with a test that fails without the fix. Then look for siblings of the
  same mistake, make it hard to repeat, and check whether anyone used it before you did. A fix also has to reach the users, and the way you tell them matters.
sheets: [Secure_Coding_with_AI_Cheat_Sheet.md, Vulnerability_Disclosure_Cheat_Sheet.md, Virtual_Patching_Cheat_Sheet.md]
resources:
  - {title: "Vulnerability Disclosure Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Vulnerability_Disclosure_Cheat_Sheet.html", type: doc, source: OWASP}
  - {title: "security.txt", url: "https://securitytxt.org/", type: doc, source: securitytxt.org}
  - {title: "CWE Top 25 Most Dangerous Software Weaknesses", url: "https://cwe.mitre.org/top25/", type: doc, source: MITRE}
opener: >-
  Someone shows that they can read another customer's invoice by changing a number. A developer adds a check for that page and closes the ticket. What might still be
  wrong?
ideas:
  - id: cause-not-symptom
    title: What to repair
    idea: >-
      The reason and not the example. If you block the attacker's exact input, a small change gets around it. Ask why the code allowed it at all.
  - id: test-first
    title: How you know that it is fixed
    idea: >-
      A test that shows the attack, fails before the fix, and passes after it. It also stops someone from removing the fix in a year because the line looked odd.
  - id: find-the-siblings
    title: The other places
    idea: >-
      People make the same mistake more than once and copy from each other. Search for the pattern the same day. Attackers read your fix and do that too.
  - id: make-it-hard-to-repeat
    title: Beyond the single fix
    idea: >-
      Move the check to a place that everything passes, change the default, remove the dangerous function, add a rule that reports it. In that order, if you can.
  - id: was-it-used
    title: The question people avoid
    idea: >-
      Did somebody use it before we knew? Look in the logs for the traces the attack would leave, and say so honestly if you cannot tell.
  - id: thank-the-messenger
    title: The person who told you
    idea: >-
      Answer quickly, keep them informed, thank them, and tell your users what they need to do. Whoever is treated badly will tell the world next time, and not you.
checks:
  - q: Why should the test be written before the fix?
    a: A test that has never failed may test nothing. Seeing it fail first proves that it catches the problem.
  - q: What is a virtual patch?
    a: A temporary rule in front of the application, such as in a firewall, which blocks a known attack until the real fix is in place.
boss:
  questions:
    - ideas: [cause-not-symptom, make-it-hard-to-repeat]
      q: >-
        A script injection was found in a comment field. The fix removes the text "<script>" from comments. Say what is wrong with that, and describe a fix for the cause.
      rubric:
        - Many other forms run script without that word, and removing can even create it anew
        - The cause is that text is put into the page without encoding
        - Fix the output, best in the common component that shows user text
        - Then look for other places which go round that component
      followups:
        - The old comments are still in the database. Does your fix cover them?
    - ideas: [test-first]
      q: >-
        Write in words the tests that you would add after a flaw through which one clinic could read another's bookings.
      rubric:
        - With two clinics, a request by one for the other's booking is refused
        - It was seen to fail on the old code
        - The same for changing, deleting, exporting and nested records
        - Best as a general test over all endpoints, so that new ones are covered
      followups:
        - Why should you also test that the clinic can still read its own?
    - ideas: [find-the-siblings, was-it-used]
      q: >-
        You have just fixed a serious flaw. It is four in the afternoon, and everybody is relieved. What do you do before you go home?
      rubric:
        - Searches the code for the same pattern and lists what was found
        - Makes sure that old logs are not deleted, and looks for signs of earlier use
        - Checks that the fix is really running everywhere, old versions and other regions included
        - Writes down what happened while people still remember
      followups:
        - You find signs of use three weeks ago. Who do you ring?
    - ideas: [thank-the-messenger]
      q: >-
        An unknown person writes that they have found a hole in your product. They give few details, and mention that they will publish in thirty days. How do you deal with them?
      rubric:
        - Answers within a day or so, politely, with a name and a safe way to send details
        - Checks it seriously, and keeps the person informed about progress and dates
        - Agrees on a date for publishing, and does not threaten with lawyers
        - Thanks them publicly if they want, and has a page or security.txt that makes this easier next time
      followups:
        - They ask for a large sum before they show details. What changes?
    - move: spot
      ideas: [cause-not-symptom, test-first, make-it-hard-to-repeat]
      q: >-
        A report said that patients could download other patients' letters through `/letters/<id>/file`. This is the proposed fix. Mark the lines that show that the problem is not really solved.
      exhibit:
        title: Pull request, fix for the letter download
        language: diff
        text: |2
           @app.get("/letters/<id>/file")
           @signed_in
           def letter_file(id):
               letter = Letter.get(id)
          +    if request.headers.get("Referer", "").find("/letters") == -1:
          +        return forbidden()
          +    log.info("letter download id=%s by=%s", id, user().id)
               return send_file(letter.path)

           @app.get("/letters/<id>/preview")
           @signed_in
           def letter_preview(id):
          +    # TODO same problem here, separate ticket
               return render_preview(Letter.get(id))

           def test_letter_file():
          +    headers = {"Referer": "https://app.acme.example/letters"}
          +    reply = as_patient("ana").get(f"/letters/{ANAS_LETTER}/file", headers=headers)
          +    assert reply.status == 200
      problems:
        - find: '+    if request.headers.get("Referer", "").find("/letters") == -1:'
          why: >-
            The header is written by the caller, and an attacker adds it. The cause is that nobody compares the letter's owner with the user.
        - find: '+    # TODO same problem here, separate ticket'
          why: >-
            The sibling was found and left open. The fix tells every reader of the code where to look. Both have to be closed together.
        - find: '+    assert reply.status == 200'
          why: >-
            The test shows only that Ana can still read her own letter. Nothing shows that somebody else cannot, and it would have passed before the fix, too.
    - ideas: [cause-not-symptom, was-it-used, thank-the-messenger]
      q: >-
        The right fix for a serious flaw takes three weeks. What do you do in the meantime, and how do you prevent the interim solution from staying for ever?
      rubric:
        - Reduces the danger at once by switching the feature off, limiting it to some users or placing a rule in front
        - Knows the limits of that rule, and watches for attempts and ways around it
        - Tells those who have to decide about risk and customers
        - Gives the interim solution an end date and an owner, and keeps the real fix at the top of the list
      followups:
        - The product manager is happy with the interim solution, since "it works". What do you say?
---

## The ticket is closed. Is the hole?

A report says: "I can read invoice 1040, which is not mine." A developer adds a check to that page and closes the ticket. Perhaps still open:

- the same invoice as a PDF, in the export, in the app's API,
- forty other pages with the same mistake,
- the question whether anyone has been reading invoices since March,
- the way in which the next page like this will be written tomorrow.

## Repair the cause

An example is not the problem. If the report used `<script>`, removing the word `<script>` closes the *example*. The attacker writes `<img onerror=…>`. Ask **why** several times:

> Why could they read it? No check of the owner.
> Why not? It was forgotten.
> Why could it be forgotten? Every function has to remember it.

The last answer is where a lasting fix begins.

Be suspicious of fixes that look for the attacker's **input**, for a header, or for a certain way of calling. Good ones make the wrong thing impossible, whatever comes in.

## A test that was red once

1. Write the attack as a test.
2. See it **fail**. Now you know that it detects the problem.
3. Fix it.
4. See it pass.

Test that the wrong person is refused *and* that the right one still gets in. In two years, someone will find your line odd and remove it. The test explains to them why it is there.

## Look for siblings

Mistakes come in families. People copy from each other, and from themselves.

- Search for the **pattern**, today. A simple text search often does it.
- Look at the function next door, and at what the same person wrote that week. This is not to blame them. It is where the siblings live.
- Fix them **together**. A public fix with "same problem in the other function, separate ticket" is a map for attackers. They compare versions for exactly this.

## Make it hard to repeat

From strongest to weakest:

1. **Impossible.** The dangerous function is gone, or the type does not fit.
2. **Safe by default.** Forgetting leads to a refusal.
3. **Noticed.** A test or rule stops it in the pull request.
4. **Known.** A sentence in the guidelines, a talk at lunch.

Most teams begin at number 4. Try to come in one step higher each time.

## Was it used?

People like to skip this one. Ask what the attack would have left behind: a user who read a thousand invoices in a row, errors from one address, a strange file name. Look back as far as the logs reach, and stop their deletion first.

You may have to say "we cannot tell". That is an honest answer, and a good reason for better logs.

## When it takes longer

Sometimes the right fix needs three weeks. Until then:

- switch the feature off, or limit it,
- put a rule in front, a **virtual patch**. It can be got around, so watch it,
- give the interim solution an **owner and an end date**. Otherwise it will celebrate birthdays.

## The person who found it

Somebody told you and not the world. That is a present.

- Make it easy, with a contact address and a `security.txt` on your site.
- Answer within a day or two, as a person.
- Say what you are doing, and when it will be done.
- Agree on when to publish. Then thank them, by name if they like.
- Do not send a lawyer.

And tell your users what they need to **do**. "Install 4.2.1 today, it closes a hole that lets others read your invoices" is better than "various improvements".

## In a review

1. Does the fix remove the cause, or only the example?
2. Was the test red before?
3. Where are the siblings?
4. How does the next developer not make this mistake?
5. Do we know whether it was used?
