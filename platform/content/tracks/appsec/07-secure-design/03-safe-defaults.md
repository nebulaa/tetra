---
title: Safe defaults
level: intermediate
needs: [secure-design.threat-modeling]
summary: |
  Most people use things the way they arrive. If the default is open, most installations will be open. Design so that doing nothing is safe, so that the unsafe choice has to
  be made on purpose, and so that errors end closed. Offer the next developer a short way that is also the safe one, keep the number of ways small, and have fewer things that can go
  wrong at all.
sheets: [Secure_Product_Design_Cheat_Sheet.md, Error_Handling_Cheat_Sheet.md, Input_Validation_Cheat_Sheet.md]
resources:
  - {title: "Secure by Design", url: "https://www.cisa.gov/securebydesign", type: doc, source: CISA}
  - {title: "The Protection of Information in Computer Systems", url: "https://web.mit.edu/Saltzer/www/publications/protection/", type: paper, source: Saltzer and Schroeder}
  - {title: "A10:2025 Mishandling of Exceptional Conditions", url: "https://owasp.org/Top10/2025/A10_2025-Mishandling_of_Exceptional_Conditions/", type: doc, source: OWASP}
opener: >-
  Two database products are equally good. One starts without a password and warns you in the manual. The other does not start until you have set one. A year later, which
  one do you expect to find open on the internet, and why?
ideas:
  - id: nobody-changes-it
    title: What a default really is
    idea: >-
      A decision for everyone who does not make one, which is nearly everybody. A warning in the manual changes little. What happens when you do nothing changes a lot.
  - id: unsafe-on-purpose
    title: How to offer a dangerous option
    idea: >-
      Make it possible, with some effort and an honest name. A setting called allowAnyoneToRead is noticed in a review. One called mode 2 is not.
  - id: fail-closed
    title: What happens when something breaks
    idea: >-
      If the check cannot be made, the answer is no. A catch block that carries on, or a missing setting that means "everybody", opens the door exactly when things go
      wrong.
  - id: easy-way-is-safe
    title: Helping the next developer
    idea: >-
      Give them one short way that does it right, and make the other ways long. Types can help, so that an unchecked value does not fit where a checked one is expected.
  - id: less-is-safer
    title: What cannot break
    idea: >-
      What is not there. Every feature, port, field and dependency is something to defend. Leave it out, switch it off, or delete it when nobody uses it.
checks:
  - q: What does "fail closed" mean?
    a: When a check cannot be carried out, the action is refused. The opposite is failing open, where errors let people through.
  - q: Why is a dangerous option better called something like dangerouslySetInnerHTML?
    a: The name warns whoever writes it and whoever reviews it, and it is easy to search for.
boss:
  questions:
    - ideas: [nobody-changes-it]
      q: >-
        Your product makes new shared folders visible to the whole company, "so people find things". Customers can change that in the settings. What do you expect to happen, and what would
        you suggest?
      rubric:
        - Nearly nobody changes the setting, so confidential things will be seen by all
        - People do not know who can see what, so show it when the folder is made
        - Start private, and make sharing easy and visible
        - Think about existing folders, since a new default does not change those
      followups:
        - Product management fears that fewer people will use sharing. How do you answer?
    - ideas: [fail-closed]
      q: >-
        A service that checks permissions is down for ten minutes. Some parts of your product stop, and others let everybody in. Which is right, and how do you decide for each part?
      rubric:
        - For protected data and actions, refuse when the check is not possible
        - Weigh what an outage costs, since in a few places such as emergency care, stopping is the greater harm
        - A short-lived stored decision can bridge a gap without opening everything
        - The choice is made beforehand, written down and tested by switching the service off
      followups:
        - Show how a single try and catch can turn this round without anyone noticing.
    - ideas: [easy-way-is-safe, unsafe-on-purpose]
      q: >-
        Developers keep making the same mistake with uploads. You have reminded them five times. Design something that makes the sixth reminder unnecessary.
      rubric:
        - One function or component that does it right, shorter than doing it by hand
        - The old ways are removed, or flagged automatically with a pointer to the new one
        - A way round exists for real exceptions, with a name that stands out in review
        - It is maintained and explained, and it is measured how much is still done the old way
      followups:
        - A team needs something your function cannot do. What then?
    - ideas: [less-is-safer]
      q: >-
        You may delete things from a five-year-old application for one week. How do you decide what goes, and how do you make sure that nothing important breaks?
      rubric:
        - Looks for unused endpoints, features, old versions of the API, accounts, dependencies and data
        - Measures use before deleting, over a long enough time to include monthly and yearly tasks
        - Switches off first, waits, then deletes, with a quick way back
        - Starts with what is reachable from outside and with sensitive data
      followups:
        - Which of these would reduce risk the most for one day's work?
    - move: spot
      ideas: [fail-closed, nobody-changes-it, unsafe-on-purpose]
      q: >-
        This module decides who may open a report. Mark the lines where an error or a missing setting opens the door.
      exhibit:
        title: reports/access.js
        language: javascript
        text: |
          const settings = {
            publicReports: process.env.PUBLIC_REPORTS !== 'false',
            sessionMinutes: Number(process.env.SESSION_MINUTES ?? 30),
          }

          export async function mayOpen(user, report) {
            if (!user) return settings.publicReports
            if (report.clinicId !== user.clinicId) return false
            try {
              const rights = await permissions.of(user.id, { timeout: 500 })
              return rights.includes('report:read')
            } catch (error) {
              log.warn('permission service unavailable', error)
              return true
            }
          }

          export async function open(req, res) {
            const report = await reports.find(req.params.id)
            if (!report || !(await mayOpen(req.user, report))) return res.sendStatus(404)
            res.json(report)
          }
      problems:
        - find: "publicReports: process.env.PUBLIC_REPORTS !== 'false',"
          why: >-
            If the setting is missing or mistyped, reports are public. Being public should need an explicit "true".
        - find: 'return true'
          why: >-
            When the permission service is slow or down, everybody in the clinic may read. An attacker can even cause that, by overloading it. Return false.
    - ideas: [nobody-changes-it, unsafe-on-purpose, less-is-safer]
      q: >-
        You are responsible for a product that customers install themselves. Name the five defaults you would insist on, and the arguments you would expect against each.
      rubric:
        - Chooses with reasons, such as no standard password, second factor for administrators, encrypted connections, automatic updates, logging without extra cost
        - Expects arguments about effort, support calls, older systems and money, and answers them
        - Offers a way out for special cases, visible and on purpose
        - Thinks about existing customers and a path for them
      followups:
        - Which one would you give up if you had to?
---

## Doing nothing

A default is a decision made for everyone who does not decide. That is nearly everyone.

For years, some popular databases started without a password and listened on every network. The manual said to change that. Tens of thousands stood open on the internet, were emptied, and held to ransom. Then the vendors changed the **default**, and new installations were closed. The manual had never managed that.

So the question for a design is not "can it be used safely?" It is **"what happens if somebody does nothing?"**

## Closed until opened

| Instead of | Better |
|---|---|
| Visible to all until restricted | Private until shared |
| Standard password `admin` | No start without your own |
| New endpoint open until somebody adds a check | Refused until a rule is declared |
| All features on | Only what you switch on |
| Old encryption allowed "for compatibility" | Off, with a setting for the few who need it |

## Dangerous, but honest

Sometimes the unsafe choice is needed. Allow it, with a little effort and a **name that tells the truth**. React's `dangerouslySetInnerHTML` is a good example. Whoever types it hesitates. Whoever reviews it sees it. And you can search for it.

`setMode(2)` does the same damage in silence.

## When something breaks

Every check can fail to happen: the service is down, the answer is late, a setting is missing. What then?

```js
try {
  return await isAllowed(user, report)
} catch (error) {
  return true      // "do not annoy the customers"
}
```

This is **failing open**. The door is unlocked precisely when things go wrong, and an attacker can sometimes *make* them go wrong. **Fail closed**: no check, no access.

There are exceptions where stopping is worse, such as a hospital in an emergency. Then decide that beforehand, on purpose, and record each use.

Look for these patterns:

- `catch` blocks that carry on,
- settings compared with `!== 'false'`, so that a typing error means "yes",
- an empty list that means "no restriction",
- a missing user that is treated as an internal call.

And show little when something fails. The user gets a plain sentence and a number, and the details go to the log.

## The next developer

Your colleagues are clever, and in a hurry, and have never read your guideline. Build for that:

- **One short way that is right.** If `saveUpload(file)` does everything properly, nobody will write their own.
- **Make wrong ways not fit.** A function that takes a `SafeHtml` and not a `string` refuses unchecked text before the program ever runs.
- **Remove the old ways**, or have an automatic check point to the new one.

If you have explained something three times, stop explaining and change the thing.

## Have less

What does not exist cannot be broken into. The endpoint nobody has used since spring, the second login "for the old app", the field with the date of birth that nobody reads, the test account. Each is work for the defender and a gift to the attacker.

Switch off, wait, delete. It is the only security measure that also makes everything faster.

## In a review

1. What is true for a customer who never opens the settings?
2. What happens when the check cannot be made?
3. What happens if a setting is missing or misspelled?
4. What is the shortest way to do this, and is it the safe one?
5. What could we remove?
