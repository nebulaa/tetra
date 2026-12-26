---
title: Identity, sessions and access
level: beginner
needs: [systems.cryptography]
summary: |
  A system first establishes who is calling, then decides what that caller may do. Proof comes
  from something you know, have or are, and more than one kind is much harder to steal. After
  sign-in a session cookie or token stands in for the person, so stealing it is as good as
  signing in. Permissions must be checked on every request, on the server.
sheets: [Authentication_Cheat_Sheet.md, Session_Management_Cheat_Sheet.md, Multifactor_Authentication_Cheat_Sheet.md, Authorization_Cheat_Sheet.md]
resources:
  - {title: "Digital identity guidelines, authentication (SP 800-63B)", url: "https://pages.nist.gov/800-63-4/sp800-63b.html", type: doc, source: NIST}
  - {title: "OAuth 2.0", url: "https://oauth.net/2/", type: doc, source: oauth.net}
  - {title: "How OpenID Connect works", url: "https://openid.net/developers/how-connect-works/", type: doc, source: OpenID Foundation}
  - {title: "Passkeys", url: "https://fidoalliance.org/passkeys/", type: doc, source: FIDO Alliance}
opener: >-
  Someone signs in with a password and a code from their phone, and an hour later an attacker is using their
  account. How could that happen?
ideas:
  - id: factors
    title: Kinds of proof
    idea: >-
      Factors are something you know, have or are. Using two kinds helps a lot, but typed codes can still be
      phished. Passkeys are bound to the real site and resist that.
  - id: sessions
    title: What stands for you afterwards
    idea: >-
      After sign-in a cookie or token represents the user. Whoever holds it is that user, so protect it, expire
      it and be able to revoke it.
  - id: authorization
    title: Signed in is not allowed
    idea: >-
      Authorization is a separate check of whether this caller may do this to this resource, made on the server
      for every request.
  - id: delegation
    title: Letting an app act for you
    idea: >-
      OAuth lets an application act with limited permission without your password, and OpenID Connect adds who
      the user is. Grant narrow scopes and check where tokens are sent.
checks:
  - q: Name the three kinds of authentication factor.
    a: Something you know, something you have and something you are.
  - q: Why can a stolen session cookie bypass multi-factor sign-in?
    a: The factors were checked when the session was created. The cookie is then accepted on its own.
  - q: What is the difference between OAuth and OpenID Connect?
    a: OAuth delegates access to resources. OpenID Connect adds a layer that says who signed in.
boss:
  questions:
    - ideas: [factors]
      q: Why is a passkey harder to phish than a one-time code sent to a phone?
      rubric:
        - A code can be typed into a fake site, which passes it to the real one
        - A passkey signs a challenge and is bound to the real site's domain
        - There is no shared secret for the user to hand over
      followups:
        - What should account recovery look like, so it does not undo this?
    - ideas: [sessions]
      q: >-
        How should a web application protect its session cookie, and what should happen when a user signs out or
        changes their password?
      rubric:
        - Set HttpOnly, Secure and a suitable SameSite value
        - Expire sessions after a limited time
        - Invalidate the session on the server at sign-out, and other sessions after a password change
      followups:
        - What does HttpOnly not protect against?
    - ideas: [authorization, delegation]
      q: >-
        A calendar app asks for permission to read and delete all your email in order to add events. What is wrong,
        and what should it ask for?
      rubric:
        - The requested scope is far wider than the task needs
        - A leaked token from the app would give that whole access
        - Ask only for the narrow calendar permission, and let the user revoke it
      followups:
        - How does this differ from giving the app your password?
---
## Who, then what

**Authentication** establishes who the caller is. **Authorization** decides whether that caller may do this to this resource. Most applications get the first roughly right and forget the second on some endpoint.

## Factors

Something you **know** (password), **have** (phone, security key) or **are** (fingerprint). A second factor stops most password reuse attacks. A code you type can be relayed by a fake site. A **passkey** uses a key pair bound to the site's domain, so a look-alike domain gets nothing useful.

## Sessions and tokens

After sign-in the server gives the browser a cookie or the client a token. It is a bearer credential: holding it is enough.

```
Set-Cookie: session=...; HttpOnly; Secure; SameSite=Lax; Max-Age=3600
```

`HttpOnly` keeps scripts from reading it, `Secure` keeps it off plain HTTP, and `SameSite` limits when other sites can cause it to be sent.

## Delegation

**OAuth 2.0** lets you grant an application limited access to your data somewhere else without giving it your password. **OpenID Connect** builds on it to tell the application who you are. Read the permissions before granting them.
