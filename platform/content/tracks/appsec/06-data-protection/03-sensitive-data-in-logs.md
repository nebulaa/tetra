---
title: Sensitive data in logs
level: beginner
needs: [data-protection.secrets-in-code]
summary: |
  Applications write down far more than people think, and logs are copied, searched and kept by many hands. Passwords, tokens, whole requests and
  personal data get in through debugging, error reports and addresses. Decide what each event needs, log by a list of allowed fields, mask in one place,
  and set a date for deletion. Text from users can also forge log lines.
sheets: [Logging_Cheat_Sheet.md, User_Privacy_Protection_Cheat_Sheet.md, Error_Handling_Cheat_Sheet.md]
resources:
  - {title: "Logging Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html", type: doc, source: OWASP}
  - {title: "A09:2025 Security Logging and Alerting Failures", url: "https://owasp.org/Top10/2025/A09_2025-Security_Logging_and_Alerting_Failures/", type: doc, source: OWASP}
  - {title: "CWE-532, Insertion of Sensitive Information into Log File", url: "https://cwe.mitre.org/data/definitions/532.html", type: doc, source: MITRE}
opener: >-
  To find an error, a developer adds a line that writes every incoming request to the log. It helps, and the line stays. What is in that log a year
  later, and who can read it?
ideas:
  - id: logs-travel
    title: Why logs are different
    idea: >-
      The database is guarded. The log is copied to a search tool, an outside service, a chat and a laptop. The same data is much easier to reach there.
  - id: how-it-gets-in
    title: The quiet ways in
    idea: >-
      Whole requests, headers with tokens, objects printed in full, error reports with variables, addresses with values in them. Hardly ever on purpose.
  - id: allow-fields
    title: Choosing what to write
    idea: >-
      Name the fields you want: who, what, which record, result. A list of forbidden words always misses the next one.
  - id: one-gate
    title: Where to mask
    idea: >-
      In one place that everything passes through, before it leaves the application, as a second net. Types that refuse to be printed catch the rest.
  - id: enough-to-investigate
    title: What must be there
    idea: >-
      Enough to answer who did what to which record. Identifiers do that without names or contents. An empty log helps only the attacker.
  - id: users-write-too
    title: When the text comes from an attacker
    idea: >-
      A line break in a user name can forge a second line, and a script can run in the tool that shows the log. Write structured data and encode it
      wherever it is shown.
checks:
  - q: Why are tokens in a web address a problem for logs?
    a: Addresses are written to the logs of servers, proxies and analytics, to the browser history, and may be passed on to other sites.
  - q: What should you do with a password found in a log?
    a: Treat it as leaked. Change it, remove it from the log and its copies, and fix the line that wrote it.
boss:
  questions:
    - ideas: [logs-travel, how-it-gets-in]
      q: >-
        Follow one line that contains a session token from the application to all the places where it ends up, and count who could use it.
      rubric:
        - Names stations such as the server, a collector, a central search tool, an archive, an outside vendor and screenshots in chat
        - Many more people read these than have access to the database
        - Anyone with the token can act as the user until it ends
        - Points out that deleting it in one place leaves the others
      followups:
        - Which of these stations would you check first for old secrets?
    - ideas: [allow-fields, enough-to-investigate]
      q: >-
        Design the log entry for "a member of staff opened a patient's record". Which fields go in, which stay out, and why is it needed at all?
      rubric:
        - Contains time, staff member's ID, clinic, patient's ID, action, result and an ID for the request
        - Leaves out the patient's name and the content of the record
        - Allows someone to answer later who looked at a record, which patients and regulators ask
        - Is itself protected against changes and has a period for keeping
      followups:
        - Is the patient's ID on its own already personal data?
    - ideas: [one-gate, allow-fields]
      q: >-
        A team filters logs with a list of words such as "password" and "token". What gets through, and how would you improve it?
      rubric:
        - Other names, other languages, nested values, free text and new fields get through
        - Turn it round, so that only named fields are written
        - Keep the filter as a second net at one common place, for known patterns such as card numbers
        - Give secrets a type of their own that prints as stars
      followups:
        - How would you test the filter?
    - ideas: [enough-to-investigate, logs-travel]
      q: >-
        After a talk about privacy, a team switches off almost all logging. What do you say, and how do you find the right amount?
      rubric:
        - Without records you cannot notice or explain an attack, and nobody can be told what was seen
        - Starts from questions that must be answered, such as logins, changes of rights, and access to sensitive records
        - Uses identifiers instead of content, and different periods for different kinds
        - Limits and records who reads the logs
      followups:
        - How long would you keep login events, and on what grounds?
    - move: spot
      ideas: [how-it-gets-in, users-write-too, one-gate]
      q: >-
        Mark the lines through which something secret or forged gets into the log.
      exhibit:
        title: payments/handler.py
        language: python
        text: |
          def pay(request, booking_id):
              log.info("pay start booking=%s user=%s", booking_id, request.user.id)
              card = request.json["card"]
              try:
                  result = provider.charge(card, amount_of(booking_id))
              except ProviderError as error:
                  log.error("charge failed booking=%s request=%s", booking_id, request.json)
                  raise PaymentFailed() from error
              log.info("pay done booking=%s reference=%s", booking_id, result.reference)
              return {"reference": result.reference}

          def refund(request, booking_id):
              reason = request.json["reason"]
              log.info(f"refund booking={booking_id} by={request.user.id} reason={reason}")
              return provider.refund(booking_id)

          def webhook(request):
              log.debug("webhook headers=%s", dict(request.headers))
              return handle(verify(request))
      problems:
        - find: 'log.error("charge failed booking=%s request=%s", booking_id, request.json)'
          why: >-
            The whole request contains the card. It is written each time something fails, which is when people share logs.
        - find: 'log.info(f"refund booking={booking_id} by={request.user.id} reason={reason}")'
          why: >-
            The reason is free text. With a line break in it, someone can add a line that looks like another person's refund. Log it as a separate, encoded
            field, or not at all.
        - find: 'log.debug("webhook headers=%s", dict(request.headers))'
          why: >-
            Headers contain signatures, cookies and authorization. "Only debug" is switched on precisely when somebody is in a hurry.
    - ideas: [how-it-gets-in, logs-travel, one-gate]
      q: >-
        You find that for eight months your application has written customers' passwords to the log whenever a login failed. What do you do?
      rubric:
        - Stop the line at once and find all copies, outside services and archives included
        - Find out who had access to the logs, and whether anyone unusual did
        - Treat the passwords as leaked, which means resets and ending sessions, also since people reuse them
        - Bring in those who decide about telling customers and authorities, and add a test that fails if it happens again
      followups:
        - Most were typing errors, not the real passwords. Does this matter?
---

## The forgotten database

You guard the database: few people get in, access is recorded, backups are encrypted. Then someone writes this:

```python
log.info("request: %s", request.json)
```

Everything that comes in is now in the log as well. And logs **travel**: to a central search tool that all engineers can use, to an outside service, to an archive, to a chat ("does anyone know this error?"), to a laptop. The same data that is locked away in one place lies open in five others.

Large companies have had to admit that they had stored passwords in plain text for years. It was never on purpose. It was a line like that.

## How it gets in

| Way in | Example |
|---|---|
| Whole requests or objects | `log.info(user)` prints every field |
| Headers | `Authorization` and `Cookie` |
| Errors | Reports that contain the variables at the moment of failure |
| Addresses | `/reset?token=…` is in the log of every proxy on the way |
| Failed logins | People type their password into the name field |
| Debug mode | Switched on "for a moment", in production |
| Outside services | Error trackers and session recorders that see the whole page |

## What to write

Think about the question somebody will ask one day: **who did what, to which record, when, from where, and did it work?**

```json
{ "time": "2026-12-01T09:14:07Z", "event": "record.viewed", "user": "u_318",
  "clinic": "c_17", "patient": "p_9921", "result": "ok", "request": "r_7f3c" }
```

There is no name and no content. Identifiers are enough to look the rest up, if you are allowed to. They are still personal data in most laws, only far less harmful.

Do not swing to the other side and log nothing. Log these at least: logins and failures, changes of rights, access to sensitive records, administrative actions, refused access. Without them, you will not notice an attack, and afterwards you cannot say what was seen.

## Allow, do not forbid

A filter for the words `password` and `token` misses `passwd`, `pwd`, `contraseña`, `secret_answer` and whatever a colleague invents next month. Turn it round: **name the fields you write**. New fields then stay out until someone decides otherwise.

Keep the filter too, as a second net:

- in **one** place that all entries go through,
- before anything leaves the application,
- for patterns such as card numbers and tokens.

A small trick helps a lot. Give secrets their own **type** that prints as `***`. Then `log.info(settings)` is harmless.

And **test** it: send a made-up password through every form, then search the logs for it.

## Text from strangers

Some of what you log was written by users. If someone's name is

```
sam\n2026-12-01 INFO refund approved by=admin
```

a plain text log now has a second, invented line. Structured logs (JSON) encode line breaks and prevent this.

The tool that **shows** logs is an application too. If it prints entries as HTML, a script in a user name runs in your administrator's browser.

## Until when?

Every kind of log needs a date for deletion. Security events a year perhaps, debugging output two weeks. Data that is gone cannot leak, and nobody can ask you for it. Restrict who reads, and record that as well.

## If it has happened

1. Stop the line.
2. Find all copies, outside services included.
3. Treat secrets as leaked, and replace them.
4. Find out who could read them, and whether somebody did.
5. Bring in those who decide about telling people.

## In a review

1. Search the logs for `@`, `Bearer`, `password`. What comes up?
2. Does anything log whole requests, headers or objects?
3. What does the error tracker receive?
4. Who can read the logs, and is that recorded?
5. When is each kind deleted?
