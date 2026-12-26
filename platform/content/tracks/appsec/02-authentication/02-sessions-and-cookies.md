---
title: Sessions and cookies
level: beginner
needs: [authentication.passwords-and-mfa]
summary: |
  After login, the browser sends a session cookie with each request, and whoever holds that cookie is the user. So it must
  be impossible to guess, hard to steal and easy to cancel. Use long random values, a new one at every login, and the cookie
  settings that keep scripts and other sites away. Sessions must end on the server, at logout, after a time limit, and when
  a password changes.
sheets: [Session_Management_Cheat_Sheet.md, Cookie_Theft_Mitigation_Cheat_Sheet.md]
resources:
  - {title: "Using HTTP cookies", url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Cookies", type: doc, source: MDN}
  - {title: "Session management, SP 800-63B-4", url: "https://pages.nist.gov/800-63-4/sp800-63b/session/", type: doc, source: NIST}
  - {title: "Session Management Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html", type: doc, source: OWASP}
opener: >-
  You sign in once in the morning, with a password and a second factor. An hour later the site still knows who you are, although you
  have not typed anything since. How does it know, and what would somebody need in order to be you?
ideas:
  - id: cookie-is-the-user
    title: What a session cookie is worth
    idea: >-
      Whoever sends it is you. It was issued after the password and the second factor, so a thief who has it needs neither.
  - id: random-and-new
    title: What the value must be
    idea: >-
      Long, random, meaningless, and new at every login. If the value from before login is kept, an attacker who planted it is
      signed in together with the victim.
  - id: cookie-settings
    title: The settings that protect it
    idea: >-
      HttpOnly keeps scripts from reading it, Secure keeps it off unencrypted connections, SameSite limits requests from other
      sites, and the __Host- prefix keeps neighbouring subdomains from planting one.
  - id: end-on-the-server
    title: What logout has to do
    idea: >-
      End the session on the server. Deleting the cookie in the browser leaves a copy working for whoever took one.
  - id: when-to-end
    title: When sessions should end
    idea: >-
      After a while without use, after a maximum age, at logout, and all of them when the password or a factor changes. For
      something serious, ask the person to prove themselves again.
  - id: theft-after-login
    title: What remains possible
    idea: >-
      Malware and phishing pages steal cookies after login. Look for sudden changes of place or device, keep lifetimes sensible,
      and let people see and end their sessions.
checks:
  - q: What does HttpOnly do, and what does it not do?
    a: It stops scripts from reading the cookie. A script on the page can still send requests, and the browser adds the cookie to them.
  - q: What is session fixation?
    a: An attacker makes a victim use a session value the attacker knows. When the victim signs in and the value stays the same, the attacker is signed in too.
  - q: Why not keep the session token in localStorage?
    a: Any script on the page can read it, so a single cross-site scripting flaw gives it away.
boss:
  questions:
    - ideas: [cookie-is-the-user, theft-after-login]
      q: >-
        An employee signs in with a hardware key, the strongest factor there is. The next day an attacker is reading their mail. How is
        that possible, and what would have limited it?
      rubric:
        - The attacker took the session cookie after login, for example through malware on the machine, and needed no factor
        - Shorter lifetimes and tying sessions to a device reduce what a copy is worth
        - A sudden change of address, country or browser should lead to a new check
        - Sensitive actions should ask for the factor again
      followups:
        - How would you end this attacker's access right now?
    - ideas: [cookie-settings]
      q: >-
        Read this header aloud and explain each part, along with the attack it makes harder:
        `Set-Cookie: __Host-sid=…; Secure; HttpOnly; SameSite=Lax; Path=/`
      rubric:
        - Secure sends it over HTTPS only, against someone listening on the network
        - HttpOnly hides it from scripts, against theft through cross-site scripting
        - SameSite=Lax leaves it out of most requests started by other sites, against request forgery
        - The __Host- prefix makes the browser insist on Secure, Path=/ and no Domain, so a subdomain cannot plant one
      followups:
        - When would you choose Strict, and what would people notice?
    - ideas: [end-on-the-server, when-to-end]
      q: >-
        A user changes their password because they suspect that somebody else is in their account. What must happen to their sessions, and
        why do sites that keep everything in a signed token struggle with it?
      rubric:
        - Every other session must end at once, or the intruder stays signed in
        - With sessions on the server that means deleting them
        - A signed token is valid until it expires, since nobody asks the server
        - Short token lifetimes, a version number for each user or a list of cancelled tokens bring back control, at the price of a lookup
      followups:
        - Should the person who changed the password stay signed in?
    - ideas: [random-and-new]
      q: >-
        An application makes session values from the user ID and the time, encrypted with a secret key. And it keeps the same value before
        and after login. What can go wrong?
      rubric:
        - Values with meaning can be forged for anyone if the key leaks or the encryption is used badly
        - A long value from a secure random generator has nothing to work out
        - Keeping the value through login allows fixation, where an attacker plants one and waits
        - Make a new one at login and at every gain of rights
      followups:
        - How would an attacker plant a cookie in somebody's browser?
    - move: spot
      ideas: [cookie-settings, end-on-the-server, random-and-new]
      q: >-
        Session handling for the Bookings application. Mark the lines that would worry you.
      exhibit:
        title: session.js
        language: javascript
        text: |
          export async function start(res, user) {
            const id = crypto.randomBytes(32).toString('base64url')
            await store.set(id, { userId: user.id, createdAt: Date.now() }, { ttl: 8 * HOUR })
            res.cookie('sid', id, {
              secure: true,
              httpOnly: false,
              sameSite: 'lax',
              domain: 'acme.example',
              path: '/',
            })
          }

          export async function load(req) {
            const id = req.cookies.sid
            return id ? store.get(id) : null
          }

          export async function end(req, res) {
            res.clearCookie('sid')
            res.redirect('/goodbye')
          }
      problems:
        - find: 'httpOnly: false,'
          why: >-
            Any script on the page can read the cookie, so one cross-site scripting flaw is enough to steal sessions.
        - find: "domain: 'acme.example',"
          why: >-
            The cookie goes to every subdomain, the forgotten ones too, and any of them can set it. Leave the domain out, and use
            the __Host- prefix.
        - find: "res.clearCookie('sid')"
          why: >-
            Only this browser forgets the cookie. The session stays in the store, and a stolen copy works until it runs out.
            Delete it from the store as well.
    - ideas: [when-to-end, theft-after-login]
      q: >-
        Choose session lifetimes for a banking app, a social network and an internal administration tool, and explain your choices. Where
        would you ask for a fresh login although the session is still good?
      rubric:
        - Weighs what a thief could do against how much a new login annoys people
        - Uses two limits, one for inactivity and one for the total age, shortest for the bank and the administration tool
        - Asks again before payments, changes of email or factors, and administrative actions
        - Notes that logins which are too frequent make people careless about typing their password
      followups:
        - "What does a \"Keep me signed in\" box promise, and how would you build it safely?"
---

## Remembering you

The web forgets. Each request stands alone, and the server does not know that you are the person who signed in a minute ago. So after login the server makes up a random value, keeps it with a note "this is user 17", and gives it to your browser as a **cookie**. The browser sends it along each time.

That value **is** you. It was given out after the password and the second factor, so whoever holds it needs neither. Attackers have noticed. Stealing cookies is now a common way around strong logins.

## A good value

- **Random** and long, at least 128 bits from a secure generator.
- **Meaningless.** It says nothing about you, so there is nothing to forge.
- **New at login.** If the value from before login is kept, an attacker can give you one they know, wait until you sign in, and be signed in with you. This is **session fixation**. Make a new value whenever someone gains rights.

Store only a hash of it on the server if you can. Then someone who reads the session table cannot use it.

## The cookie's settings

```http
Set-Cookie: __Host-sid=k3J…; Secure; HttpOnly; SameSite=Lax; Path=/
```

| Setting | Means | Against |
|---|---|---|
| `Secure` | Only over HTTPS | Listening on the network |
| `HttpOnly` | Scripts cannot read it | Theft through cross-site scripting |
| `SameSite=Lax` | Sent on a normal click from another site, but not with its forms or scripts | Request forgery |
| `SameSite=Strict` | Never sent when coming from another site | The same, stronger, but links into your site arrive signed out |
| no `Domain` | Only this exact host gets it | A weak neighbour, such as an old blog on a subdomain |
| `__Host-` | The browser refuses the cookie unless it has `Secure`, `Path=/` and no `Domain` | Cookies planted by a subdomain |

`HttpOnly` does not make scripts harmless. A hostile script on your page cannot read the cookie, and it can still **send requests** which carry it.

Do not put session tokens into `localStorage`. Every script on the page can read them there.

## Ending it

A session has to end:

- at **logout**,
- after some time **without use**,
- at a **maximum age**, however busy it was,
- when the **password or a factor changes**: all others at once,
- when an administrator removes the person.

And it must end **on the server**. Clearing the cookie only tells this browser to forget it. A copied value would still work.

This is where signed tokens such as JWTs are awkward. The server checks the signature and asks nobody, so it cannot take a token back. Keep them short-lived, or keep a list you look at. The APIs module says more.

## Ask again

Some actions deserve a fresh proof even inside a good session: paying, changing the email address or password, adding a factor, exporting everything, giving someone administrator rights. Then a stolen session can look, but it cannot take over.

## Noticing theft

You cannot prevent every theft, so make copies worth less:

- Watch for a session that jumps to another country or another kind of browser, and ask for a new login.
- Show people their active sessions, with a button to end them.
- Tell them about logins from new devices.
- Where it is supported, tie the session to a key inside the device, so that a copied cookie is useless elsewhere.

## In a review

1. Where is the session stored, and who can read it?
2. Is there a new value after login?
3. Sign out, then send the old cookie again. What happens?
4. Change the password. Are the other sessions gone?
5. Which actions ask for a fresh login?
