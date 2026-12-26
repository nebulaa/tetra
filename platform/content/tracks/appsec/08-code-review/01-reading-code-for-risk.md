---
title: Reading code for risk
level: advanced
needs: [injection.sql-injection, browser.cross-site-scripting]
summary: |
  Nobody can read everything with full attention, so a security review starts with where to look. Follow data from the places where strangers can enter to the places where it
  does something. Read access checks, queries, files, secrets and settings first. Ask what is missing, since the worst flaws are lines that were never written. Then
  write comments that explain the risk and help the author.
sheets: [Secure_Code_Review_Cheat_Sheet.md]
resources:
  - {title: "Secure Code Review Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Secure_Code_Review_Cheat_Sheet.html", type: doc, source: OWASP}
  - {title: "How to do a code review", url: "https://google.github.io/eng-practices/review/reviewer/", type: doc, source: Google}
  - {title: "OWASP Juice Shop, an insecure application to practise on", url: "https://owasp.org/www-project-juice-shop/", type: lab, source: OWASP}
opener: >-
  A colleague asks you to look over a change for security problems. It has 600 lines, and you have half an hour. Where do you look first?
ideas:
  - id: start-with-purpose
    title: Before the first line
    idea: >-
      Find out what the change is for, who can use it and what data it touches. Without the purpose you see typing errors and miss that everybody can now
      see everybody's bills.
  - id: source-to-sink
    title: How to follow the danger
    idea: >-
      From where a stranger's data comes in to where it does something: a query, a command, a page, a file, an address. On the way, ask who checked it, and for
      what.
  - id: risky-places-first
    title: Where to spend attention
    idea: >-
      New endpoints, login and access checks, queries, uploads, cryptography, money, settings and dependencies. A change of colour can wait.
  - id: read-the-absence
    title: The hardest thing to see
    idea: >-
      What is not there. The missing owner in a query, the missing limit, the missing test for a refusal. Compare with a similar piece of code that does it right.
  - id: comments-that-help
    title: What a good comment contains
    idea: >-
      What can happen, how, and what would fix it, and how serious you think it is. About the code and never about the person. A question is often the better start.
checks:
  - q: What do "source" and "sink" mean in a code review?
    a: A source is a place where data from outside enters. A sink is a place where it has an effect, such as a query, a command or a page.
  - q: Why is comparing with similar code useful?
    a: Missing checks are hard to see alone. Next to four functions that have the check, the fifth without it stands out.
boss:
  questions:
    - ideas: [start-with-purpose, risky-places-first]
      q: >-
        You review a change called "Improve performance of reports". What would you want to know before you open the code, and which parts would you read first?
      rubric:
        - Asks how it was made faster, since caches and shared results often lose the separation between customers
        - Asks who can see the reports and what is in them
        - Reads new cache keys, changed queries and removed conditions first
        - Notes that harmless titles can hide changes to access
      followups:
        - What in the change itself would make you suspicious of the title?
    - ideas: [source-to-sink]
      q: >-
        Take a file name that a user enters on an upload. Follow it in words through a typical application and list the places where it can do harm.
      rubric:
        - In the path when it is stored, where ../ leads elsewhere
        - In a command that works on the file
        - In a page or download header that shows the name, as script or a broken header
        - In queries and log lines, and later again when it is read from the database
      followups:
        - At which of these places would you fix it, and why not once at the entrance?
    - ideas: [read-the-absence]
      q: >-
        Give examples of flaws that cannot be seen in the changed lines. How do you find them anyway?
      rubric:
        - A missing check of the owner, a missing limit, a missing cancellation of sessions, a forgotten second place that needs the same change
        - Compare with neighbouring functions that do the same kind of thing
        - Use a short list of questions for each kind of change
        - Open the whole file and the callers, and not only the coloured lines
      followups:
        - Which question would you put on the list for a new endpoint?
    - ideas: [comments-that-help]
      q: >-
        Rewrite this comment so that the author understands it and is not offended: "This is totally insecure!! Did you even think about injection?"
      rubric:
        - Names the line and what someone could do with it, with a short example
        - Suggests a concrete way to fix it
        - Says how serious it is and whether it has to be done before merging
        - Talks about the code and leaves out blame and exclamation marks
      followups:
        - The author answers "but nobody can reach this". How do you go on?
    - move: spot
      ideas: [read-the-absence, risky-places-first, source-to-sink]
      q: >-
        This change adds sharing of bookings with an outside doctor. Lines with + are new. Mark the new lines that you would stop.
      exhibit:
        title: Pull request, share a booking
        language: diff
        text: |2
           @app.get("/bookings/<id>")
           @signed_in
           def read(id):
               return own_booking(user(), id).to_json()

          +@app.post("/bookings/<id>/share")
          +@signed_in
          +def share(id):
          +    booking = Booking.get(id)
          +    link = Share.create(booking=booking, token=secrets.token_urlsafe(32))
          +    mail.send(request.json["to"], subject="A booking for you", body=link.url)
          +    audit("booking.shared", user(), booking.id)
          +    return {"ok": True}
          +
          +@app.get("/shared/<token>")
          +def shared(token):
          +    link = Share.get(token=token)
          +    if link is None:
          +        return not_found()
          +    return link.booking.patient.to_json()
      problems:
        - find: '+    booking = Booking.get(id)'
          why: >-
            The function above uses own_booking, and this one does not. Any signed-in person can share any booking, and so read it.
        - find: '+    return link.booking.patient.to_json()'
          why: >-
            The link was meant for one booking, and this returns the whole patient. It also has no expiry check. Return only the fields the doctor needs, while the
            link is valid.
    - ideas: [start-with-purpose, risky-places-first, comments-that-help]
      q: >-
        More and more of the code in your company is written by an AI assistant, and changes get larger and arrive faster. How does your way of reviewing change?
      rubric:
        - The author stays responsible, and must be able to explain what the change does
        - Asks for smaller changes with a clear purpose, and does not mistake tidy code for right code
        - Watches for typical trouble, such as invented dependencies, missing checks for ownership, and tests that only confirm what the code does
        - Leaves simple patterns to automatic checks, and saves people for purpose and access
      followups:
        - Would you let an AI do the review as well? Under which conditions?
---

## You cannot read everything

After an hour, or a few hundred lines, attention drops. A review that gives every line the same attention gives none of them enough. If you approve a change, you should still read every line that a person wrote. A security review adds an order: **where to look first**, and where to look twice.

## 1. What is it for?

Before the code, read the description. What changes for whom? Which data is involved? Who can reach it? If nobody can say that in two sentences, ask. "Speed up reports" can mean "one cache for all customers".

Is it too large? Ask for it in pieces. That is not rude. It is the most effective thing a reviewer can do.

## 2. Go to the risky places

| Look at | Ask |
|---|---|
| New endpoints, jobs, message handlers | Who can call it? |
| Lookups by an ID | Whose record is it? |
| Queries, commands, templates, addresses | Does text from outside get in? |
| Uploads and parsers | What if the file is hostile? |
| Login, sessions, tokens | What ends it? |
| Money and state | What happens the second time? |
| Settings, headers, permissions | Is something opened? |
| New dependencies | Who makes this, and do we need it? |
| Removed lines | What did they protect? |

Read the last row twice. A deleted check looks like tidying up.

## 3. Follow the data

Pick a place where a stranger's data comes in, the **source**. Follow it to a place where it does something, the **sink**.

```
request.json["to"] ──▶ mail.send(to=…)          who may send mail to whom, how often?
filename           ──▶ open("/data/" + name)    what about ../ ?
comment            ──▶ database ──▶ page        encoded when it is shown?
```

Remember the detour through the database. What a stranger wrote last year is still a stranger's text.

## 4. Look for what is missing

The worst flaws are not in any line. They are lines **nobody wrote**. You cannot see them by looking harder. These help:

- **Compare.** Four functions call `own_booking()`, and the fifth calls `Booking.get()`.
- **Open the file.** The coloured lines show what changed, and not what should have changed as well.
- **Keep a short list** for each kind of change. For an endpoint: login, permission, owner, limits, log, a test for the refusal.
- **Look at the tests.** If there are only tests for success, nobody has thought about failure.

## 5. Say it so that it helps

> `Booking.get(id)` loads any clinic's booking, so a signed-in user could share a record that is not theirs. `own_booking(user(), id)`, as in `read` above, would prevent that. I think this has to be fixed before we merge.

It contains what can happen, how, what to do, and how urgent it is. It is about the code, never about the person.

If you are not sure, **ask**: "What stops another clinic from calling this?" The answer is often "Oh." And if you did not look at something, say so. "I checked the access rules, and not the image code" is far more useful than "LGTM".

Praise good solutions too. People repeat what is noticed.

## Code written by machines

Much code now comes from an AI assistant. It is tidy, it runs, and it sounds confident. Check it for the same things, with a little more doubt about:

- **checks that depend on your business**, which the assistant could not know,
- **dependencies** that do not exist or have odd names,
- **tests** which confirm what the code does instead of what it should do,
- and size, because it costs nothing to produce.

Whoever submits it is the author, and has to be able to explain it. An assistant can also help with the review. It does not get tired by line 900. It does not carry the responsibility either.

## In a review

1. Can I say in two sentences what this change is for?
2. Where can a stranger's data get in, and where does it go?
3. What was removed?
4. What would I expect to see here that is not here?
5. What did I not look at, and have I said so?
