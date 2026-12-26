---
title: Object-level access (IDOR)
level: beginner
needs: []
summary: |
  Knowing who someone is does not tell you which records are theirs. When an application takes an ID from a request and
  returns the matching record without checking the owner, anyone who is signed in can read or change other people's
  data by trying other IDs. This is called broken object level authorization, or IDOR. The fix is to include the owner
  in every lookup, on the server, for every kind of access, and to do it in a shared place.
sheets: [Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.md, Authorization_Cheat_Sheet.md]
resources:
  - {title: "A01:2025 Broken Access Control", url: "https://owasp.org/Top10/2025/A01_2025-Broken_Access_Control/", type: doc, source: OWASP}
  - {title: "API1:2023 Broken Object Level Authorization", url: "https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/", type: doc, source: OWASP}
  - {title: "Access control vulnerabilities, with labs", url: "https://portswigger.net/web-security/access-control", type: lab, source: PortSwigger}
opener: >-
  You are signed in to a shop. The page for your order ends in /orders/1041. You change it to 1040 and press Enter. What
  should happen, and what has to be true in the code for it to happen?
ideas:
  - id: who-is-not-may
    title: Two different questions
    idea: >-
      Signing in answers "who are you?". It says nothing about "may you see this one?". The second question has to be asked
      again for every record.
  - id: request-is-a-claim
    title: What an ID in a request is worth
    idea: >-
      Everything in a request was written by the sender: the address, the body, headers, hidden fields. An ID says which
      record they want. It is not evidence that they may have it.
  - id: owner-in-the-query
    title: Where to put the check
    idea: >-
      Put the owner in the lookup itself: this ID and this owner. A record that is not theirs is then simply not found, and
      there is no moment at which the code holds somebody else's data.
  - id: every-way-in
    title: Which requests need it
    idea: >-
      All of them. Reading, changing, deleting, exporting, downloading a file, a nested record, a list of IDs. Attackers try
      the ones people forget.
  - id: random-ids-help-little
    title: What unguessable IDs give you
    idea: >-
      Long random IDs stop people from counting upwards. They still leak through links, logs, exports and other pages, so
      they slow an attacker down and never replace the check.
  - id: test-with-two
    title: How to find a missing check
    idea: >-
      Make two accounts. Take a request that works for the first, and send it as the second. If it works, a check is
      missing. A machine can do this for every endpoint, every night.
checks:
  - q: What is an insecure direct object reference?
    a: The application uses an ID from the request to fetch a record without checking that the caller may have it.
  - q: Why is it not enough to hide the button for records a user may not open?
    a: The user can send the request without the page. Only a check on the server counts.
  - q: Should a refused lookup answer 403 or 404?
    a: Both stop the access. 404 also avoids confirming that the record exists, which matters when existence is itself sensitive.
boss:
  questions:
    - ideas: [who-is-not-may, request-is-a-claim]
      q: >-
        A developer says "The endpoint is safe, you have to be logged in". The endpoint is GET /invoices/{id}. Explain what is
        wrong, and what an attacker with a free account would do.
      rubric:
        - Being logged in proves who the caller is, and not that this invoice is theirs
        - The attacker opens an account and requests other IDs, by hand or with a script
        - The server has to compare the invoice's owner with the caller for each request
      followups:
        - What would you look for in the logs to see whether it has already happened?
    - ideas: [owner-in-the-query, every-way-in]
      q: >-
        Show in words or code how you would load a record safely, and compare that with loading it first and checking the owner
        afterwards.
      rubric:
        - The query contains both the ID and the owner taken from the session, never from the request
        - Loading first and checking later works only if nobody forgets, and data may already have been used or logged
        - The same rule must hold for update, delete, export and nested records
        - Putting it into a shared function or scoped query removes the chance to forget
      followups:
        - A record can be shared with colleagues. How does your query change?
    - ideas: [random-ids-help-little]
      q: >-
        A team replaces numeric IDs with random UUIDs and closes the ticket about missing ownership checks. What do you say?
      rubric:
        - The check is still missing, so anyone who learns an ID gets the record
        - IDs leak through shared links, logs, browser history, exports and other API answers
        - Random IDs are worth having as a second layer because they stop counting
        - The ticket stays open until the server checks ownership
      followups:
        - Name three places in a normal application where a UUID ends up in front of the wrong person.
    - ideas: [test-with-two, every-way-in]
      q: >-
        You have one afternoon to test an API for this weakness. You have its documentation and may create accounts. Describe what
        you would do.
      rubric:
        - Create at least two accounts with their own records, in different customers where that exists
        - Record the requests of the first, and repeat them with the second one's session
        - Cover changing and deleting, files, exports, nested records and IDs in the body, as well as reading
        - Check the result from the owner's side, because a refused answer can hide a change that was made
      followups:
        - Which results would you want to turn into an automatic test?
    - move: spot
      ideas: [request-is-a-claim, owner-in-the-query, every-way-in]
      q: >-
        These are four handlers of the bookings API. `user` comes from a checked session. Mark every line that lets a clinic
        reach another clinic's bookings.
      exhibit:
        title: bookings/api.py
        language: python
        text: |
          @app.get("/bookings/{booking_id}")
          def read(booking_id, user=Depends(signed_in)):
              return db.one("SELECT * FROM bookings WHERE id = ? AND clinic_id = ?", booking_id, user.clinic_id)

          @app.delete("/bookings/{booking_id}")
          def cancel(booking_id, user=Depends(signed_in)):
              db.run("DELETE FROM bookings WHERE id = ?", booking_id)
              return {"cancelled": booking_id}

          @app.get("/export")
          def export(clinic_id, user=Depends(signed_in)):
              log.info("export by %s", user.id)
              rows = db.all("SELECT * FROM bookings WHERE clinic_id = ?", clinic_id)
              return as_csv(rows)

          @app.post("/bookings")
          def create(body: NewBooking, user=Depends(signed_in)):
              return db.insert("bookings", patient=body.patient, at=body.at, clinic_id=user.clinic_id)
      problems:
        - find: 'db.run("DELETE FROM bookings WHERE id = ?", booking_id)'
          why: >-
            Reading checks the clinic, and cancelling does not. Any signed-in clinic can cancel any booking by its number.
        - find: 'rows = db.all("SELECT * FROM bookings WHERE clinic_id = ?", clinic_id)'
          why: >-
            The query is limited to a clinic, but the clinic comes from the request. It must come from the session, as in the
            other handlers.
    - ideas: [every-way-in, who-is-not-may]
      q: >-
        An endpoint takes a list of document IDs and returns them all as one ZIP file. How can this go wrong even if the endpoint for a
        single document is correct, and how should it behave when three out of five IDs are not the caller's?
      rubric:
        - The check has to be made for every ID in the list, and bulk endpoints are often written separately and forget it
        - Checking only the first, or checking after the file is built, leaks the others
        - Refuse the whole request, or leave out the ones not found, and choose one behaviour on purpose
        - Do not reveal which of the refused documents exist
      followups:
        - The ZIP is built later by a background job. Who is the caller then?
---

## Two questions

Every request to an application raises two questions.

1. **Who are you?** This is authentication. Signing in answers it.
2. **May you do this, to this thing?** This is authorization. Signing in does **not** answer it.

Most teams get the first right, because a framework does it for them. The second depends on what a record means in your application, and no framework knows that. So it is forgotten, one endpoint at a time. Broken access control is number one in the OWASP Top 10.

## What it looks like

```python
@app.get("/orders/{order_id}")
def read(order_id, user=Depends(signed_in)):
    return db.one("SELECT * FROM orders WHERE id = ?", order_id)
```

The user is signed in. The query is safe from injection. And anyone with an account can read every order in the shop by counting: 1040, 1039, 1038.

This is called **broken object level authorization**, or BOLA. The older name is **insecure direct object reference**, IDOR.

## An ID is a wish

Everything in a request was written by whoever sent it: the address, the body, hidden form fields, headers. The page you built is only one way to send it.

So an ID in a request says "I want this one". It is a wish and not a permission. The same goes for `user_id`, `account` or `role` when they arrive in the request. Take the caller's identity from the **session**, which your server made, and nothing else.

## Put the owner in the query

```python
db.one("SELECT * FROM orders WHERE id = ? AND customer_id = ?", order_id, user.id)
```

If the order is not theirs, there is no row, and the answer is "not found". Compare it with the other way:

```python
order = db.one("SELECT * FROM orders WHERE id = ?", order_id)
if order.customer_id != user.id:      # must be remembered in every handler
    raise Forbidden()
```

This works too. But somebody must remember it every time, and for a moment the code holds data the caller may not see. That data can end up in a log or an error message.

Better still, do it in **one** place. Give handlers an object that can only see the caller's records, such as `orders_of(user).get(order_id)`. Then the safe way is also the short way.

## Every way in

Attackers do not stop at the obvious page. Check all of these:

| Way in | Why it is forgotten |
|---|---|
| Update and delete | Only reading was tested |
| Nested records, `/orders/7/notes/3` | The order was checked, and whether note 3 belongs to it was not |
| Lists of IDs | Only the first is checked |
| Exports and reports | Written later by somebody else |
| Files and images | Served from storage, past the application |
| Background jobs | The job runs as the system and not as the user |
| Old versions of the API | Nobody looks at `/v1` any more |

## Do random IDs help?

A little. With `/orders/7f3c9b1e-…` nobody can count to the next one. But IDs were never meant to be secret. They appear in links, browser history, logs, emails and the answers of other endpoints. Use random IDs as a second layer. They do not replace the check.

## 403 or 404?

Both keep the data safe. `404` also hides that the record exists. That matters when existence tells a story, for example that a person is a patient. Choose one, and use it everywhere.

## Finding it

You need no special tools:

1. Make two accounts, A and B, each with some records.
2. As A, use the application and keep the requests.
3. Send the same requests with B's session.
4. Anything that works is a finding. Check as A whether something **changed** too, because an error message does not prove that nothing happened.

Then have a machine do it. A test that walks through all endpoints as the wrong user finds the next mistake on the day it is made.

## In a review

1. For each ID in a request: where is the owner checked?
2. Does any identity come from the request instead of the session?
3. Do update, delete, export and file download have the same check as reading?
4. Could a new endpoint be written tomorrow without the check, and would anyone notice?
