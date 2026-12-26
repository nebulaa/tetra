---
title: Business logic flaws
level: advanced
needs: [secure-design.threat-modeling]
summary: |
  Some attacks use only allowed functions, in an order or amount that nobody planned for. They refund twice, buy minus one item, skip the payment step or act twice in the
  same instant. Scanners see nothing unusual. Write down what must always be true, let the server decide state, price and order, make important actions happen exactly once,
  and test what a dishonest customer would try.
sheets: [Business_Logic_Security_Cheat_Sheet.md, Abuse_Case_Cheat_Sheet.md, Transaction_Authorization_Cheat_Sheet.md]
resources:
  - {title: "Business logic vulnerabilities, with labs", url: "https://portswigger.net/web-security/logic-flaws", type: lab, source: PortSwigger}
  - {title: "Race conditions, with labs", url: "https://portswigger.net/web-security/race-conditions", type: lab, source: PortSwigger}
  - {title: "A06:2025 Insecure Design", url: "https://owasp.org/Top10/2025/A06_2025-Insecure_Design/", type: doc, source: OWASP}
opener: >-
  A shop lets you put things into a cart and choose how many. The code is free of injection and every page checks your login. How might you still leave with something
  you did not pay for?
ideas:
  - id: correct-but-wrong
    title: Flaws without a bug
    idea: >-
      The program does what it was told. The rule itself had a gap, such as a refund without asking whether one has been given. Only someone who knows the purpose sees
      it.
  - id: never-trust-the-price
    title: What the server must decide
    idea: >-
      Price, discount, state and total. If the browser sends them, somebody will change them. Take the item's number, and look the rest up.
  - id: steps-out-of-order
    title: Skipping and repeating steps
    idea: >-
      Every step is a request that can be sent alone. The server has to know which state a thing is in, and which moves are allowed from there.
  - id: twice-at-once
    title: Two requests in the same instant
    idea: >-
      Both check, both find enough balance, both spend it. Check and change must be one action in the database, or be locked.
  - id: exactly-once
    title: Making repetition harmless
    idea: >-
      Give each important action a number of its own. If it arrives again, return the first result instead of acting again. Honest networks repeat requests too.
  - id: always-true
    title: How to find and test them
    idea: >-
      Write sentences that must always hold, such as "refunds never exceed payments". Check them in the code, in tests, and in the real data every night.
checks:
  - q: What is a race condition?
    a: The result depends on which of two simultaneous actions comes first. Between a check and the action, another request can change what was checked.
  - q: What is an idempotency key?
    a: A value sent with a request so that the server recognises a repeat and carries out the action only once.
boss:
  questions:
    - ideas: [never-trust-the-price, correct-but-wrong]
      q: >-
        Look at an ordinary checkout and list the values a customer could change in the request. For each, say what the server should do.
      rubric:
        - Names price, quantity, currency, discount, delivery cost, status and customer number
        - The server looks prices and discounts up itself and calculates the total again
        - Quantities have a sensible range and are whole numbers above zero
        - Who the customer is comes from the session, and state changes only through the server's own steps
      followups:
        - What happens to a cart if the price changes while it is open?
    - ideas: [twice-at-once]
      q: >-
        A gift card has 50 on it. Someone sends twenty purchases of 50 in the same instant, and five go through. Explain how, and fix it in two different ways.
      rubric:
        - Several requests read the balance before any of them wrote it
        - One way is a single statement that reduces the balance only if there is enough, and then checks whether a row was changed
        - Another is a lock on the card for the length of the transaction, or a rule in the database that refuses negative values
        - Checking in the application first and writing later does not fix it, however fast it is
      followups:
        - How would you write a test that finds this?
    - ideas: [exactly-once, steps-out-of-order]
      q: >-
        The payment provider sends your server a message when a payment has succeeded. Sometimes it arrives twice, sometimes late, and sometimes an attacker sends one. Design
        the receiver.
      rubric:
        - Checks the signature and time of the message, or asks the provider directly
        - Remembers the number of each message, and does nothing on a repeat
        - Compares amount, currency and order with its own records
        - Allows only sensible changes of state, so that a late message does not reopen a cancelled order
      followups:
        - What should your server answer to a repeat, and why?
    - ideas: [always-true]
      q: >-
        Write five sentences that must always be true for a system that sells event tickets, and say where each one would be checked.
      rubric:
        - Gives real rules, such as no seat sold twice, no ticket without a payment, refunds not above the payment, limits per person, used tickets not refundable
        - Puts the hardest ones into the database as constraints
        - Checks others in one place in the code, with tests
        - Has a regular check over the real data to catch what slipped through
      followups:
        - One of your sentences is broken in the real data. What do you do first?
    - move: spot
      ideas: [never-trust-the-price, twice-at-once, exactly-once]
      q: >-
        Patients pay for visits and can get their money back if they cancel in time. Mark the lines that can be used to gain money.
      exhibit:
        title: billing/service.py
        language: python
        text: |
          def pay(user, booking_id, body):
              booking = own_booking(user, booking_id)
              if booking.state != "open":
                  raise Refused("already handled")
              amount = Decimal(body["amount"])
              charge = provider.charge(user.card, amount, key=f"pay-{booking.id}")
              db.run("UPDATE bookings SET state='paid', charge=? WHERE id=?", charge.id, booking.id)

          def cancel(user, booking_id):
              booking = own_booking(user, booking_id)
              if booking.starts_at - now() < hours(24):
                  raise Refused("too late to cancel")
              if booking.state == "paid":
                  provider.refund(booking.charge)
              db.run("UPDATE bookings SET state='cancelled' WHERE id=?", booking.id)

          def use_voucher(user, booking_id, code):
              booking = own_booking(user, booking_id)
              used = db.run("UPDATE vouchers SET used_by=? WHERE code=? AND used_by IS NULL", booking.id, code)
              if used.rows != 1:
                  raise Refused("voucher not valid")
              apply_voucher(booking, code)
      problems:
        - find: 'amount = Decimal(body["amount"])'
          why: >-
            The patient decides how much to pay. The amount belongs to the booking and has to come from there.
        - find: 'provider.refund(booking.charge)'
          why: >-
            Several cancellations at the same moment all see "paid", and each asks for a refund before the state changes. Change the state first in one conditional update, as
            the voucher does, and give the refund a key of its own.
    - ideas: [steps-out-of-order, correct-but-wrong, always-true]
      q: >-
        A service gives new customers a free month and 20 credit for each friend they bring. Describe how you would exploit it, and then how you would protect it without ruining it for
        honest people.
      rubric:
        - Many accounts by one person, inviting oneself, cancelling and starting again, or selling the credit
        - Pays the reward only after something that costs a cheat effort, such as a friend's first real payment
        - Limits per payment method, device or household, and a ceiling for each person
        - Watches for unusual patterns, and accepts a small loss as a cost of marketing
      followups:
        - At which amount of fraud would you end the offer?
---

## Everything worked

A clinic books, pays, cancels and gets its money back. Then it presses "cancel" again, and gets it back again. No injection, no broken login. Each function did what its ticket asked for. Nobody had written "but only once".

That is a **business logic flaw**. The software is right, and the **rule** has a gap. Scanners find nothing, because nothing looks broken. You need to know what the software is *for*.

## The usual gaps

### Trusting the browser with numbers

```json
{ "item": 17, "quantity": 1, "price": 0.01 }
```

The page showed the right price. The request says something else. Take the item's number and look up the **price yourself**. The same goes for discounts, currency, totals, state and who somebody is.

And check the **range**. A quantity of `-3` makes the total smaller. So does `0.0001`.

### Steps out of order

A checkout has pages: address, payment, confirmation. For an attacker they are four requests, to be sent in any order. What if someone calls "confirmation" without paying?

Keep the **state** on the server, along with the allowed moves:

```
open ──pay──▶ paid ──cancel──▶ refunded
  └──cancel──▶ cancelled
```

From `refunded`, no arrow leads anywhere. Anything not drawn is refused.

### Twice in the same instant

```python
if card.balance >= 50:          # twenty requests are all here, all see 50
    card.balance -= 50          # and all go on
```

Between the check and the change there is a gap, and requests fit through it. This is a **race condition**. Being fast does not close the gap. Making check and change **one action** does:

```sql
UPDATE cards SET balance = balance - 50 WHERE id = 7 AND balance >= 50;
```

If no row was changed, there was not enough. A lock on the row or a constraint in the database (`CHECK (balance >= 0)`) also works.

### Once means once

Networks lose answers, and honest programs try again. So the same request arrives twice, even without an attacker. Give each important action its own **idempotency key**:

- The first time, act and store the result under the key.
- After that, return the stored result and do nothing.
- Check first that the caller may see that result. Knowing a key is not permission.

Payment providers offer this for charges and refunds. Use it, and handle their messages to you in the same way.

### Generous offers

A free month, credit for each friend, a discount for new customers. Each is a small machine that gives out money. Ask what happens if one person has a thousand email addresses.

## Finding them

**Ask the people who run the business.** Support and accounting usually know the tricks already.

**Ask what is worth cheating for.** Money, credit, scarce places, other people's data, a better rank.

**Try the odd things**: twice, at the same time, backwards, zero, minus one, a huge number, somebody else's voucher, after cancelling, one second before the deadline.

**Write down what must always be true:**

- Refunds for a booking never exceed what was paid.
- A seat belongs to at most one ticket.
- Nobody approves their own request.

These sentences are the best product of the whole exercise. Put the hardest into the database as constraints, check others in one place in the code, and test them with odd sequences.

Then run them over the **real data** every night. "Bookings with more refunded than paid: 0." The day this number is 1, you know before the accountant does.

## In a review

1. Which numbers does the server take from the request?
2. For each important action, what happens the second time? And twice at once?
3. Can the steps be sent in another order?
4. Which sentences must always be true, and who checks them?
5. What would you do with this feature if you wanted money?
