---
title: Account recovery
level: intermediate
needs: [authentication.passwords-and-mfa]
summary: |
  Forgotten passwords and lost phones are normal, so every application has a second way in. That way is also a login, and it
  is often the weakest one. A safe reset uses a random link that works once and for a short time, says the same thing
  whether or not the account exists, ends old sessions and tells the owner. Changing the email address, losing a second
  factor and calling support need the same care.
sheets: [Forgot_Password_Cheat_Sheet.md, Choosing_and_Using_Security_Questions_Cheat_Sheet.md]
resources:
  - {title: "Forgot Password Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html", type: doc, source: OWASP}
  - {title: "Account recovery and events, SP 800-63B-4", url: "https://pages.nist.gov/800-63-4/sp800-63b/events/", type: doc, source: NIST}
  - {title: "Password reset poisoning", url: "https://portswigger.net/web-security/host-header/exploiting/password-reset-poisoning", type: lab, source: PortSwigger}
opener: >-
  A site has excellent passwords and second factors. Under the login form there is a small link: "Forgot your password?" Why might an
  attacker go there first?
ideas:
  - id: recovery-is-a-login
    title: What the "forgot" link really is
    idea: >-
      A second front door. It lets someone in without the password, so an account is only as strong as this path.
  - id: good-reset-link
    title: What a reset link needs
    idea: >-
      A long random value, tied to one account, valid for a short time, used once, and stored as a hash. Asking for a new one
      cancels the old.
  - id: say-the-same
    title: What the page should answer
    idea: >-
      The same sentence, after about the same time, whether or not the account exists. Otherwise it tells strangers who your
      users are.
  - id: link-to-your-own-site
    title: How links end up with the attacker
    idea: >-
      Some applications build the link from the name in the request, which the sender controls. Then the victim gets a real mail
      with a link to the attacker's site. Use a fixed address from your settings.
  - id: after-the-reset
    title: What to do once it is done
    idea: >-
      End all other sessions, cancel other links, and tell the owner on every channel you have. Do not quietly remove the second
      factor.
  - id: other-side-doors
    title: The other ways round
    idea: >-
      Changing the email address, losing the phone, calling support. Each can take over an account, so each needs proof, a
      message to the old address, and sometimes a wait.
checks:
  - q: Why should a password reset not switch off the second factor?
    a: Then access to the mailbox alone would be enough to take over the account, and the second factor would protect nothing.
  - q: Why are security questions a poor way to recover an account?
    a: The answers can be looked up, guessed or leaked, and they cannot be changed.
boss:
  questions:
    - ideas: [good-reset-link, say-the-same]
      q: >-
        Design "Forgot your password?" from the click to the new password. Say what is stored, what is sent, and what each step protects
        against.
      rubric:
        - Answers the same way for every address, and limits how often mail is sent
        - Makes a long random token, stores a hash of it with the account and an expiry, and sends it in a link
        - Accepts it once, sets the new password, and cancels all other tokens
        - Ends existing sessions and sends a notice that the password was changed
      followups:
        - Why store a hash of the token when it lives for only half an hour?
    - ideas: [link-to-your-own-site]
      q: >-
        A victim receives a genuine password reset mail from a company, sent by the company's own server. The link leads to an attacker's
        website. How did the attacker do it, and how is it fixed?
      rubric:
        - The attacker asked for a reset for the victim and changed the Host header, or a similar one, in the request
        - The application built the link from that header
        - If the victim clicks, or a scanner opens the link, the token reaches the attacker, who uses it on the real site
        - Build links from a fixed, configured address, and refuse unknown host names
      followups:
        - Which other mails from an application might have this mistake?
    - ideas: [other-side-doors, recovery-is-a-login]
      q: >-
        Someone borrows a colleague's unlocked laptop for two minutes. Show how that can become a lasting takeover of an account, and which
        checks prevent it.
      rubric:
        - They change the email address or add their own passkey or factor, and later use recovery
        - Ask for a fresh login before such changes
        - Tell the old address at once, with a way to undo it
        - A waiting time before the new address can be used for recovery gives the owner a chance
      followups:
        - What if the owner's mailbox was open on the laptop as well?
    - ideas: [after-the-reset, other-side-doors]
      q: >-
        A user has lost their phone, and with it their second factor. They still know the password. What should they go through to get back
        in, and what if they have no recovery codes?
      rubric:
        - Recovery codes given out at setup, each usable once, are the simplest way back
        - A second registered factor avoids the problem
        - Without either, use stronger proof and a waiting time, with notices on every known channel
        - Say openly that some accounts cannot be recovered, if that is the choice, before people sign up for it
      followups:
        - How would an attacker with the password abuse this path?
    - move: spot
      ideas: [good-reset-link, link-to-your-own-site, after-the-reset]
      q: >-
        A password reset, in two functions. Mark the lines that let someone take over an account.
      exhibit:
        title: auth/reset.py
        language: python
        text: |
          SAME_ANSWER = "If this address has an account, we have sent a link."

          def request_reset(request, email):
              user = users.find(email)
              if user and not limiter.too_many(f"reset:{user.id}"):
                  token = f"{random.randint(0, 999999):06d}"
                  resets.save(user.id, sha256(token), expires=now() + minutes(30))
                  link = f"https://{request.headers['Host']}/reset?token={token}"
                  mail.send(user.email, "Reset your password", link)
              return SAME_ANSWER

          def finish_reset(token, new_password):
              row = resets.find(sha256(token))
              if row is None or row.expires < now():
                  return "This link is no longer valid."
              users.set_password(row.user_id, new_password)
              sessions.end_all(row.user_id)
              mail.send(users.email(row.user_id), "Your password was changed", HELP_TEXT)
              return "Done. Please sign in."
      problems:
        - find: 'token = f"{random.randint(0, 999999):06d}"'
          why: >-
            There are only a million values, from a generator that is not made for secrets, and nothing limits guesses when the
            token is used. Take a long value from a secure generator.
        - find: |-
            link = f"https://{request.headers['Host']}/reset?token={token}"
          why: >-
            The host comes from the request. An attacker can have a genuine mail sent to the victim with a link to their own site.
        - find: 'users.set_password(row.user_id, new_password)'
          why: >-
            The token is never deleted, here or later, so the same link works again until it expires. Remove it in the same step
            that sets the password.
    - ideas: [recovery-is-a-login, other-side-doors]
      q: >-
        Support agents can change the email address of an account after a phone call. Attackers have started to call. Rebuild the
        process without making life impossible for people who really lost access.
      rubric:
        - Agents do not decide alone from a conversation, and the tool enforces the steps
        - Proof comes from something set up earlier, and not from facts that can be looked up, such as a birthday
        - The old address is told, and the change waits for a day or more, longer for powerful accounts
        - Changes by support are recorded and reviewed, and agents are trained and thanked for saying no
      followups:
        - What would you measure to see whether attackers have moved on?
---

## The other front door

People forget passwords and lose phones. So each application has a way to get in **without** them. Seen from the attacker's side, that is a second front door, usually with less attention paid to it. If the main door needs a hardware key and this one needs an email, then your security is an email.

## A reset, step by step

```
"Forgot?" ─▶ same answer for everybody
          ─▶ mail with a random link
link      ─▶ new password
          ─▶ link cancelled · sessions ended · notice sent
```

**The answer.** "If this address has an account, we have sent a link." The same for all, and equally fast. If sending mail makes the real case slower, send it in the background. Otherwise people can test who is a customer, which matters a great deal for a clinic or a dating site.

**The token.** Long and random from a secure generator, tied to one account, valid for perhaps half an hour, usable **once**. Store its hash. For that half hour the token is as good as a password, so somebody who reads the table should not be able to use it.

**Limits.** On mails per account, so nobody can flood a mailbox, and on wrong tokens.

**Afterwards.** Delete the token and all others of this account. End other sessions, since the reset may be happening *because* somebody is in there. Send a notice. Let the person sign in normally instead of signing them in automatically, so the second factor is still asked for.

## The poisoned link

Where does the application get its own address for the link?

```python
link = f"https://{request.headers['Host']}/reset?token={token}"
```

The `Host` header is sent by the caller. An attacker asks for a reset for the victim and writes their own site there. The victim gets a **genuine** mail, from your server, with a link that delivers the token to the attacker. Take the address from your settings.

## The side doors

| Way round | What to ask for |
|---|---|
| Change of email address | A fresh login, confirmation from the new address, a notice with "undo" to the old one |
| New second factor or passkey | A fresh login, and a notice |
| Lost second factor | Recovery codes, or another registered factor |
| Sign in with another provider | Does it connect to an existing account only because the email matches? Has that provider checked the email? |
| Calling support | A fixed process that the agent cannot shorten |

A second factor that a password reset removes is not a second factor.

## Losing the second factor

Plan for it on the day it is set up:

1. Encourage **two** factors, such as a phone and a laptop.
2. Give out **recovery codes**, each valid once, to print or keep in a password manager.
3. If all is lost, ask for strong proof, wait a day or more, and announce it on every channel. The wait gives the true owner time to say "that was not me".

For some products the honest answer is that an account cannot be recovered. That is acceptable when people know it beforehand.

## People on the phone

Many large break-ins of recent years began with a call to a help desk. The caller knew names, employee numbers and birthdays, all of it easy to find, and was in a hurry.

- Do not use facts as proof. Facts can be looked up.
- Use something that exists already: a known device, a manager who confirms on a number from the directory, a video call with somebody who knows them.
- Build the steps into the **tool**, so that a kind agent cannot skip them.
- Praise the agent who said no to a real director.

Security questions ("your first pet?") are facts as well. Leave them out.

## In a review

1. List every way into an account without the password. Which one is weakest?
2. Use a reset link twice. What happens?
3. Send a reset with a different `Host` header and read the mail.
4. Does a reset leave the second factor in place?
5. What can one support agent change alone?
