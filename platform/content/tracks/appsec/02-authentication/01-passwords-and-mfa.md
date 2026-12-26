---
title: Passwords and MFA
level: beginner
needs: []
summary: |
  Attackers rarely guess passwords one by one. They reuse leaked ones, try common ones on many accounts, or ask for them on
  a fake page. Store passwords with a slow algorithm made for the purpose, prefer length to strange characters, refuse
  known leaked ones, and add a second factor. Codes can be typed into a fake page, while passkeys only work for the real
  site, which is why they resist phishing.
sheets: [Authentication_Cheat_Sheet.md, Password_Storage_Cheat_Sheet.md, Multifactor_Authentication_Cheat_Sheet.md, Passkey_Security_Cheat_Sheet.md]
resources:
  - {title: "Digital Identity Guidelines, SP 800-63B-4", url: "https://pages.nist.gov/800-63-4/sp800-63b.html", type: doc, source: NIST}
  - {title: "Authentication vulnerabilities, with labs", url: "https://portswigger.net/web-security/authentication", type: lab, source: PortSwigger}
  - {title: "Passkeys, a guide for developers", url: "https://passkeys.dev/", type: doc, source: passkeys.dev}
opener: >-
  A database of a million users has been stolen from a small online shop, passwords included. Why should you care, if you have
  never bought anything there?
ideas:
  - id: reuse-is-the-attack
    title: How most accounts are entered
    idea: >-
      With passwords leaked somewhere else. People reuse them, so attackers try whole lists against every other site. This is
      credential stuffing, and it needs no guessing.
  - id: slow-on-purpose
    title: How to store a password
    idea: >-
      As the result of a slow algorithm made for passwords, such as Argon2id, with a random salt for each one. Fast hashes let
      a thief try billions a second.
  - id: length-not-symbols
    title: What makes a password good
    idea: >-
      Length, and not being on a list of leaked ones. Rules about symbols and forced changes lead people to Password1! and then
      Password2!.
  - id: codes-can-be-relayed
    title: Where codes stop helping
    idea: >-
      A code from a text message or an app can be typed into a fake page, which passes it on within seconds. It stops a leaked
      password. It does not stop a good phishing page.
  - id: passkeys-know-the-site
    title: Why passkeys resist phishing
    idea: >-
      The browser ties a passkey to the real site's name. On a look-alike page it does not work, however well the person was
      fooled. And the site stores no secret worth stealing.
  - id: slow-down-attempts
    title: Limiting attempts without locking people out
    idea: >-
      Count by account, by address and by pattern, and slow down gradually. Locking after five failures hands attackers a
      button that locks anyone out.
checks:
  - q: Why does each password need its own salt?
    a: Equal passwords then give different results, so a thief cannot use prepared tables or crack many accounts at once.
  - q: What is credential stuffing?
    a: Trying email and password pairs leaked from one site on other sites, because people reuse them.
  - q: Why does a passkey not work on a phishing page?
    a: It is bound to the real site's domain, and the browser will not offer it to another one.
boss:
  questions:
    - ideas: [slow-on-purpose]
      q: >-
        Passwords are stored as SHA-256 with a salt. A developer says that this is fine, because SHA-256 has never been broken.
        Explain why it is a poor choice and what to use.
      rubric:
        - The thief does not break the hash, they guess passwords and compare, and SHA-256 is very fast to try
        - A password algorithm such as Argon2id, scrypt or bcrypt is slow, and Argon2id also needs memory, which makes special hardware less useful
        - The salt is right and stops prepared tables, but does not slow down guessing at one account
        - Existing hashes can be upgraded at the next login, or wrapped in the new algorithm at once
      followups:
        - How would you choose how slow it should be?
    - ideas: [reuse-is-the-attack, slow-down-attempts]
      q: >-
        Your login page allows ten attempts per minute from each address. Why does that hardly slow down credential stuffing, and
        what would you add?
      rubric:
        - The attempts come from thousands of addresses, with one or two for each account
        - Watch for patterns across accounts, such as a rise in failures or many unknown user names
        - Check passwords against known leaks when they are set and at login
        - A second factor or passkey makes a correct leaked password useless on its own
      followups:
        - What would go wrong if you locked each account after five failures?
    - ideas: [codes-can-be-relayed, passkeys-know-the-site]
      q: >-
        Compare a code by text message, a code from an app, an approval message on the phone, and a passkey. Which attacks does each
        stop?
      rubric:
        - All of them stop someone who has only a leaked password
        - Text messages can be stolen by taking over the phone number, and are the weakest
        - Codes and approvals can be relayed through a fake page, and approvals can be sent until a tired person says yes
        - Passkeys and hardware keys are tied to the site's name, so a fake page gets nothing
      followups:
        - Is a text message better than no second factor?
    - ideas: [length-not-symbols]
      q: >-
        A company demands a password with a capital, a digit and a symbol, changed every 60 days. Write a better rule and defend it.
      rubric:
        - Require length, with at least 15 characters where the password stands alone, and allow long phrases and all characters
        - Refuse passwords that are common or known to be leaked
        - Change only when there is a sign of theft, since forced changes lead to small predictable steps
        - Allow pasting, so that password managers work
      followups:
        - An auditor insists on the 60 days. What do you show them?
    - move: spot
      ideas: [slow-on-purpose, slow-down-attempts, reuse-is-the-attack]
      q: >-
        This is a login function under review. Mark the lines that help an attacker.
      exhibit:
        title: auth/login.py
        language: python
        text: |
          def login(email, password, address):
              user = users.find(email.strip().lower())
              if user is None:
                  return error("No account with this email address")

              if limiter.too_many(f"account:{user.id}"):
                  return error("Too many attempts. Try again in a few minutes.")

              digest = hashlib.sha256((user.salt + password).encode()).hexdigest()
              if not hmac.compare_digest(digest, user.password_hash):
                  limiter.count(f"account:{user.id}")
                  log.warning("failed login %s %s from %s", email, password, address)
                  return error("Email or password is wrong")

              log.info("login %s from %s", user.id, address)
              return start_session(user)
      problems:
        - find: 'return error("No account with this email address")'
          why: >-
            The answer differs for addresses that exist, so an attacker can sort a long list into customers and strangers. Use the
            same answer, and take about the same time.
        - find: 'digest = hashlib.sha256((user.salt + password).encode()).hexdigest()'
          why: >-
            SHA-256 is fast. If the table is stolen, billions of guesses a second are possible. Use Argon2id or another password
            algorithm.
        - find: 'log.warning("failed login %s %s from %s", email, password, address)'
          why: >-
            It writes the attempted password to the log. Most failed attempts are typing errors, so the log fills with
            passwords that are nearly right.
    - ideas: [passkeys-know-the-site, codes-can-be-relayed]
      q: >-
        You want to bring passkeys to a product with 200,000 users who sign in with a password and a code. Plan it, and say what
        attackers will try once most people have changed.
      rubric:
        - Offer it right after a normal login, when the person is already proven, and explain it in one sentence
        - Encourage a second passkey or another safe way back, so a lost phone does not mean a lost account
        - Keep the old way for a while, and require passkeys first for administrators
        - Attackers move to what is still weak, such as the password fallback, recovery, the help desk and stolen sessions
      followups:
        - When would you switch the password off entirely for an account?
---

## How accounts really get entered

Films show someone guessing. Reality is duller:

| Attack | How it works |
|---|---|
| **Credential stuffing** | Pairs leaked from site A are tried on site B, by the million |
| **Password spraying** | One common password is tried on many accounts, so no account sees many failures |
| **Phishing** | A fake page asks for it, and people type it in |
| **Offline cracking** | A stolen table of hashes is worked on at home, without limits |

The first works because people reuse passwords. Your site can be perfect and still be entered with a password lost by somebody else.

## Storing them

Never store the password. Store the result of a one-way function, and compare results.

Which function matters a lot. SHA-256 is an excellent hash and a **poor password hash**, because it is fast. A thief with your table tries billions of guesses a second. Passwords need something **slow on purpose**.

| Use | When |
|---|---|
| **Argon2id** | First choice. OWASP suggests at least 19 MiB of memory, 2 passes, 1 lane |
| scrypt | If Argon2id is not available |
| bcrypt | Older systems. Cost 10 or more. Ignores everything after 72 bytes |
| PBKDF2 | Where FIPS rules apply. 600,000 rounds or more with HMAC-SHA-256 |

Each password gets a random **salt**, stored next to it. Two people with the same password then have different hashes, and the thief has to work on each one separately. The libraries do this for you.

To upgrade old hashes, compute the new one when a person next signs in. For those who never return, wrap the old hash inside the new algorithm.

## Rules that help

Current NIST guidance reads very differently from the old habits:

- **Length counts.** At least 15 characters if the password stands alone, 8 if there is a second factor. Allow 64 and more.
- **No rules about symbols.** They give you `Password1!`.
- **No forced changes** on a calendar. They give you `Password2!`. Change when there is a sign of theft.
- **Refuse known leaked passwords.** There are lists and services for this which never see the full password.
- **Allow pasting.** Password managers need it.

## Second factors

A second factor means that a leaked password is not enough. They are not all equal:

| Factor | Stops a leaked password | Stops a fake page |
|---|---|---|
| Text message | Yes, unless the phone number is stolen | No |
| Code from an app | Yes | No |
| "Approve" on the phone | Yes, unless a tired person taps yes | No |
| **Passkey or hardware key** | Yes | **Yes** |

A modern phishing page does not only collect the password. It sits in the middle, asks for the code, and uses it at once on the real site. The person sees a normal login. The attacker has the session.

Still, any second factor beats none by a long way.

## Passkeys

With a passkey, your device holds a private key and the site holds the public one. To sign in, the device signs a fresh challenge.

- The browser ties the key to the site's **name**. On `app-example.com` it will not offer the key for `app.example.com`. The person can be fooled completely, and nothing is lost.
- The site stores only public keys. A stolen table is worth nothing.
- There is nothing to remember, type or reuse.

What remains is the way around it. If "I lost my device" leads to an email with a link, the account is as strong as the mailbox.

## Limiting attempts

Count failures in several ways:

- per **account**, against guessing at one person,
- per **address**, against simple scripts,
- **overall**, because a sudden rise in failures or unknown names means that someone is working through a list.

Slow down step by step. Do not lock hard after five failures: anyone who knows an email address could then lock its owner out for ever.

## Small leaks

- Say "Email or password is wrong" for both cases, and take equally long.
- Never log passwords, not even failed ones. Most are the right one with a typing error.
- Compare hashes with a function that takes constant time.

## In a review

1. Which algorithm stores the passwords, and with which settings?
2. Can someone sign in with a password that is known to be leaked?
3. What would a fake login page get out of your users?
4. What does the login page tell a stranger about who has an account?
