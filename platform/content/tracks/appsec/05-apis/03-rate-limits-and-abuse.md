---
title: Rate limits and abuse
level: intermediate
needs: [authentication.sessions-and-cookies]
summary: |
  Some attacks use an application exactly as it was built, only a million times. They guess codes, copy whole catalogues, create fake
  accounts or run up the bill. Limit by who is calling and by what an action costs, not only by address. Put bounds on the size of each
  request, slow down gradually, tell honest clients what is happening, and watch the business numbers that attackers move.
sheets: [Bot_Management_and_Anti-Automation_Cheat_Sheet.md, Denial_of_Service_Cheat_Sheet.md, Credential_Stuffing_Prevention_Cheat_Sheet.md, GraphQL_Cheat_Sheet.md]
resources:
  - {title: "API4:2023 Unrestricted Resource Consumption", url: "https://owasp.org/API-Security/editions/2023/en/0xa4-unrestricted-resource-consumption/", type: doc, source: OWASP}
  - {title: "API6:2023 Unrestricted Access to Sensitive Business Flows", url: "https://owasp.org/API-Security/editions/2023/en/0xa6-unrestricted-access-to-sensitive-business-flows/", type: doc, source: OWASP}
  - {title: "Automated Threats to Web Applications", url: "https://owasp.org/www-project-automated-threats-to-web-applications/", type: doc, source: OWASP}
opener: >-
  An endpoint sends a text message with a login code to any phone number you enter. It has no bug at all. How could somebody use it to hurt the
  company that runs it?
ideas:
  - id: allowed-but-too-often
    title: Attacks without a flaw
    idea: >-
      Each request is allowed. The harm lies in the number: guessed codes, copied data, fake accounts, costs. No scanner will find this.
  - id: count-the-right-thing
    title: What to count
    idea: >-
      Addresses are cheap, and attackers own thousands. Count by account, by key, by target and by the action itself, several of them at the
      same time.
  - id: cost-per-request
    title: One request can be enough
    idea: >-
      A page size of a million, a deeply nested query, a huge file. Set upper limits for size, depth and time as well as for number.
  - id: guard-the-business
    title: Limits that fit the action
    idea: >-
      Think about what a person would do. Nobody needs fifty password resets a day or two hundred carts. The limit belongs to the action and
      its price.
  - id: slow-before-stop
    title: How to say no
    idea: >-
      Slow down, ask for another proof, then refuse, with a clear answer and a time to come back. Hard locks hurt honest people and can be
      used against them.
  - id: watch-the-numbers
    title: How you notice
    idea: >-
      Through things like messages sent, sign-ups per hour, failed codes and money spent per customer. Give each a normal value and an alert.
checks:
  - q: Why is a limit for each IP address not enough?
    a: Attackers spread requests over thousands of addresses, while whole offices or mobile networks share one.
  - q: What should an API answer when a limit is reached?
    a: Status 429, with a Retry-After header, so that honest clients know when to try again.
boss:
  questions:
    - ideas: [allowed-but-too-often, guard-the-business]
      q: >-
        Pick a normal web shop and name four ways to harm it without using a single software flaw. For each, name a limit that would help.
      rubric:
        - Gives real examples, such as trying stolen cards, buying up stock, guessing vouchers, copying all prices or flooding a phone with messages
        - Says who loses what in each case
        - The limits fit the action, such as per card, per customer, per voucher or per phone number
        - Notes that a general limit for each address would miss most of them
      followups:
        - Which of the four would the shop notice first, and from what?
    - ideas: [count-the-right-thing, slow-before-stop]
      q: >-
        A six-digit code confirms each login. Work out how an attacker could guess it, and design the limits.
      rubric:
        - There are a million values, so with unlimited tries one is found soon, even more so when many accounts are tried in parallel
        - A few tries for each code, and then a new code is needed
        - A limit for each account over time as well, so that asking for new codes does not reset everything
        - Watching the number of failures overall catches attacks spread over many accounts
      followups:
        - How do you prevent someone from locking out a victim with this?
    - ideas: [cost-per-request]
      q: >-
        An API allows 100 requests a minute, and one customer still brings the database to its knees. How is that possible, and what do you set?
      rubric:
        - One request can be very expensive, through page size, wide date ranges, search patterns, nested queries or exports
        - Set upper limits on size, depth, range and time for every request
        - Count cost and not only requests, for example points for each query
        - Move heavy work into jobs with a queue for each customer, so that one cannot starve the others
      followups:
        - How would you find your most expensive request?
    - ideas: [slow-before-stop, watch-the-numbers]
      q: >-
        Support reports that some honest customers are refused by the new limits. How do you judge that, and what do you change?
      rubric:
        - Look at who reached which limit, and whether their use looks like people or programs
        - Start limits in observing mode, so that the numbers are known before anybody is refused
        - Give clear answers with a time to retry, and higher limits for known customers
        - Prefer a further proof to a refusal where it is doubtful
      followups:
        - What would you say to a customer whose program really is badly written?
    - move: spot
      ideas: [count-the-right-thing, cost-per-request, guard-the-business]
      q: >-
        Clinics call this API, and patients confirm their phone number with it. Mark the lines that can be abused by calling them often or with
        unusual values.
      exhibit:
        title: api/limits.py
        language: python
        text: |
          @app.post("/confirm/send")
          @limit("20/minute", key=client_address)
          def send_code(phone):
              code = secrets.randbelow(10**6)
              codes.save(phone, code, minutes=5)
              sms.send(phone, f"Your code is {code:06d}")

          @app.post("/confirm/check")
          @limit("5/hour", key=lambda r: r.json["phone"])
          def check_code(phone, code):
              return codes.use(phone, code)

          @app.get("/bookings")
          @limit("60/minute", key=api_key)
          def bookings(request, user=Depends(signed_in)):
              size = int(request.args.get("size", 50))
              return db.page("bookings", clinic=user.clinic_id, size=size)

          @app.get("/health")
          def health():
              return {"ok": True}
      problems:
        - find: '@limit("20/minute", key=client_address)'
          why: >-
            Every message costs money and annoys somebody. Twenty a minute from each of a thousand addresses, to one number or to expensive
            ones, is allowed here. Limit by phone number, by country and in total.
        - find: 'size = int(request.args.get("size", 50))'
          why: >-
            The caller may ask for ten million rows at once, sixty times a minute. Set a highest value.
    - ideas: [guard-the-business, count-the-right-thing, watch-the-numbers]
      q: >-
        Someone copies your complete public list of clinics every night from thousands of addresses. Is that a security problem? Discuss what you would
        do, and what you would leave alone.
      rubric:
        - The data is public, so the question is what the harm is, such as load, competition or spam to the clinics
        - Looks at whether the list shows more than it needs to, such as direct email addresses
        - Raises the effort with limits by behaviour, and offers a proper interface for honest users
        - Accepts that determined copying of public pages cannot be fully stopped
      followups:
        - How would your answer change if the list showed which doctors work on which days?
---

## Working as designed

Your application has an endpoint that sends a login code by text message. It has no bug. Overnight, someone calls it two hundred thousand times, with numbers in countries where they earn a share of each message. You get the bill.

Not every attack needs a flaw. Some use the application **exactly as built**, only far too often:

| Abuse | Who pays |
|---|---|
| Trying leaked passwords or six-digit codes | Your users |
| Testing stolen cards with small purchases | You, in fees |
| Buying up all the tickets | Your real customers |
| Guessing voucher numbers | You |
| Flooding a phone or mailbox | Some stranger, in your name |
| Copying your whole catalogue | You, in load and business |
| Creating ten thousand accounts for the free offer | You |

Scanners do not find this. Somebody has to ask "what if a person did this all night?"

## What to count

A limit for each **IP address** is the first idea and the weakest. Attackers rent thousands of addresses in ordinary homes. And one address may be a whole hospital.

Count several things at once:

- by **account** or **API key**, the most reliable once somebody is signed in,
- by **target**: this phone number, this voucher, this card,
- by **action**, because login needs a tighter limit than the home page,
- **in total**, because 40,000 failed logins in an hour mean something, wherever they come from.

Counting by address stays as a rough base. Be careful with *how* you learn the address: headers such as `X-Forwarded-For` can be written by the caller unless your own proxy sets them.

## One request can be enough

A limit of 100 requests a minute does not help against:

```
GET /orders?size=10000000&from=1970-01-01
```

Set a ceiling for everything that a caller can turn up: page size, date range, file size, length of a text, number of items in a list, time. In GraphQL, a query can nest without end and hold a hundred operations, so limit **depth** and **cost**, not only the number of requests.

Put heavy work into a queue, with a share for each customer. Then one customer's giant export slows down only that customer.

## Fit the limit to the action

Think about a person. How often does someone reset a password? Twice on a bad day. How many text messages does a phone need in an hour? Three, perhaps. The right limit is often **far** lower than the technical one, and nobody honest ever sees it.

For what costs real money, set a daily ceiling as well. If it is reached, a person looks.

## Saying no

1. **Slow down.** Half a second more hardly bothers a person, and ruins a guessing attack.
2. **Ask for more**: a second factor, a confirmed email, a puzzle.
3. **Refuse**, with `429 Too Many Requests` and a `Retry-After` header.

Avoid hard locks that a stranger can trigger for somebody else. Try new limits in a mode that only records whom they would have refused.

Puzzles such as CAPTCHAs hold up simple programs. Better ones solve them or pay people to. They also shut out people with disabilities. Use them rarely.

## Noticing

Technical graphs may look normal while you are being robbed. Watch the numbers that attackers move: codes sent, sign-ups for each hour, share of failed logins, refused cards, vouchers tried, money spent for each customer. Know what is normal, and set an alert.

## In a review

1. Which actions cost us money each time?
2. What happens if a person repeats this all night? A thousand accounts?
3. Which values in a request have no upper limit?
4. What do we count besides the address?
5. Who would notice, and from what?
