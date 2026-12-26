---
title: JWT pitfalls
level: intermediate
needs: [apis.oauth-and-oidc]
summary: |
  A JSON Web Token carries statements and a signature, so an API can check it without asking anybody. That is its strength and its trouble. The
  content can be read by all, the check must be done with a fixed algorithm and the right key, and the token stays valid until it expires. Check
  issuer, audience and expiry each time, keep tokens short-lived, and prefer ordinary sessions where nothing speaks for tokens.
sheets: [JSON_Web_Token_Cheat_Sheet.md, REST_Security_Cheat_Sheet.md]
resources:
  - {title: "JSON Web Token best current practices, RFC 8725", url: "https://www.rfc-editor.org/rfc/rfc8725.html", type: doc, source: IETF}
  - {title: "JWT attacks, with labs", url: "https://portswigger.net/web-security/jwt", type: lab, source: PortSwigger}
  - {title: "Introduction to JSON Web Tokens, with a decoder", url: "https://www.jwt.io/introduction", type: doc, source: Auth0}
opener: >-
  A server gives you a note that says "This is Kim, a normal user", with a signature at the bottom. You hand the note back with each request. What
  can the server be sure of, and what can it not know?
ideas:
  - id: signed-not-secret
    title: What the signature does
    idea: >-
      It shows that nobody changed the content. It hides nothing. Anyone holding the token can read it, so no secrets belong inside.
  - id: fix-the-algorithm
    title: Who chooses how it is checked
    idea: >-
      You do, in your code. The token names an algorithm, and an attacker wrote that token. Libraries that obeyed it accepted "none", or used a
      public key as a shared secret.
  - id: check-the-claims
    title: What a valid signature leaves open
    idea: >-
      Whether the token was meant for you, comes from the right issuer and is still valid. A real token for another service is well signed and
      still wrong here.
  - id: cannot-take-back
    title: The price of not asking
    idea: >-
      The server asks nobody, so a token works until it expires, even after logout or dismissal. Keep it to minutes, or keep a list you
      look at.
  - id: key-is-everything
    title: What the key is worth
    idea: >-
      Whoever has the signing key can be anybody. With a shared secret, everyone who checks can also sign. Prefer a key pair, and plan how
      to change it.
  - id: maybe-a-session
    title: When not to use one
    idea: >-
      For one web application with one server, a random session value is simpler, smaller and can be cancelled. Tokens earn their place between
      services.
checks:
  - q: Can the user read what is inside a normal JWT?
    a: Yes. It is only encoded. The signature prevents changes and does not hide anything.
  - q: Why must the audience be checked?
    a: A token can be genuine and meant for another service. Without the check, that service or its users can use it at yours.
boss:
  questions:
    - ideas: [signed-not-secret]
      q: >-
        A developer puts the customer's discount level and internal credit rating into a JWT, since "it is signed". What do you say?
      rubric:
        - Everyone with the token can read it, the customer first of all
        - The signature only prevents changes
        - The values are frozen until the token expires, even when they change in the database
        - Put in an identifier and look the rest up, or encrypt if it truly has to travel
      followups:
        - How would you show this to them in ten seconds?
    - ideas: [fix-the-algorithm, key-is-everything]
      q: >-
        Explain the "alg none" attack and the confusion between RS256 and HS256. What one habit prevents both?
      rubric:
        - With none, the library accepted a token without any signature because the token said so
        - With the confusion, the server checks an HMAC with its public key as the secret, and the attacker knows that public key
        - In both, the attacker chose the method through the token's header
        - Give the library a fixed list of allowed algorithms, with the key type to match
      followups:
        - The header can also name a key or an address for keys. What could go wrong there?
    - ideas: [cannot-take-back, maybe-a-session]
      q: >-
        An employee is dismissed at ten o'clock. At eleven they are still downloading files with their token. Explain why, and compare three ways to
        fix it.
      rubric:
        - The API checks only the signature and the expiry, and neither knows about the dismissal
        - Short lifetimes with refresh limit the time to minutes, and the refresh is refused
        - A list of cancelled tokens or a version number for each user works at once and costs a lookup
        - Sessions on the server avoid the problem, where one application is all there is
      followups:
        - What lifetime would you choose, and why not one minute?
    - ideas: [check-the-claims]
      q: >-
        Two services trust the same issuer. A user has access to the harmless one only, and gets into the other. How, and what was missing?
      rubric:
        - The token for the first service was sent to the second, which checked the signature and the issuer only
        - The audience names the service a token is for, and each service must insist on its own name
        - A type or purpose should be checked too, so that an ID token is not taken for an access token
        - Rights should be looked at for the service in question
      followups:
        - How would you test all your services for this?
    - move: spot
      ideas: [fix-the-algorithm, cannot-take-back, key-is-everything]
      q: >-
        Mark the lines that make these tokens easier to forge or misuse.
      exhibit:
        title: lib/tokens.js
        language: javascript
        text: |
          const SECRET = process.env.TOKEN_SECRET || 'change-me'

          export function issue(user) {
            const claims = {
              iss: 'https://api.acme.example',
              aud: 'bookings',
              sub: user.id,
              clinic: user.clinicId,
            }
            return jwt.sign(claims, SECRET, { algorithm: 'HS256' })
          }

          export function check(token) {
            const { header } = jwt.decode(token, { complete: true })
            return jwt.verify(token, SECRET, {
              algorithms: [header.alg],
              issuer: 'https://api.acme.example',
              audience: 'bookings',
            })
          }
      problems:
        - find: "const SECRET = process.env.TOKEN_SECRET || 'change-me'"
          why: >-
            If the setting is missing somewhere, the application runs happily with a secret that everyone can guess. Refuse to start instead.
        - find: "return jwt.sign(claims, SECRET, { algorithm: 'HS256' })"
          why: >-
            There is no expiry, so a stolen token works for ever. Set one of a few minutes.
        - find: 'algorithms: [header.alg],'
          why: >-
            The list of allowed algorithms comes from the token itself, so the sender decides how it is checked. Write the algorithm into the
            code.
    - ideas: [key-is-everything, check-the-claims]
      q: >-
        The key that signs all your tokens was committed to a repository by accident. Go through your response, and design it so that next time takes an
        hour and not a week.
      rubric:
        - Treat it as stolen, since anybody with it can make a token for any user
        - Publish a new key, sign with it, and stop accepting the old one, which ends all present sessions
        - Look for tokens that your issuer never issued, for example by comparing with its records
        - Next time, several keys with identifiers can be valid at once, so changing is routine, and the private key stays in a key service
      followups:
        - How do services learn about a new key without a release?
---

## A signed note

A **JSON Web Token** (JWT) has three parts, joined by dots:

```
eyJhbGciOi… . eyJzdWIiOi… . 3f9aK…
header        claims        signature
```

```json
{ "iss": "https://login.example", "aud": "invoices", "sub": "user_17", "exp": 1767225600 }
```

Whoever receives it can check the signature and believe the content, **without asking anybody**. That is useful when many services have to know who is calling. It is also where all the trouble comes from.

## You can read it

The parts are encoded and not encrypted. Paste a token into a decoder and there it is. So put nothing inside that the holder should not see: no internal notes, no passwords, no more personal data than needed.

## Who chooses the algorithm?

The header says how the token was signed: `"alg": "RS256"`. The header is part of the token, and the token comes from the **caller**. Early libraries believed it:

- **`none`**. The token says "I am not signed", and the library says "fine".
- **Confusion.** The server expects RS256, where it checks with a *public* key. The attacker writes `HS256`, where one secret both signs and checks, and signs with the public key, which everybody knows. The library uses the same key to check, and it matches.

Today's libraries make you say which algorithms you accept. Say it as a **constant**:

```python
jwt.decode(token, PUBLIC_KEY, algorithms=["RS256"], audience="invoices", issuer=ISSUER)
```

And never fetch the key from an address that the token gives you.

## Well signed and still wrong

| Claim | Question | Without the check |
|---|---|---|
| `iss` | Who issued it? | Another issuer's token is accepted |
| `aud` | Is it meant for **me**? | A token for the lunch app opens payroll |
| `exp` | Is it still valid? | A token from last year works |
| type | What sort of token is it? | An ID token is taken for an access token |

After that you know who is calling. You still have to check what they may do and whose record it is.

## You cannot take it back

Because the server asks nobody, it does not hear that the user has signed out, changed the password or been dismissed. The token works until `exp`.

| Way out | Works after | Price |
|---|---|---|
| Lifetime of 5 to 15 minutes, with a refresh token | Minutes | A refresh now and then |
| List of cancelled tokens | At once | A lookup for each request |
| A version number on the user | At once | The same |
| Sessions on the server | At once | The same, and no JWT at all |

If you look something up on every request anyway, ask yourself what the token is for.

## The key

Whoever holds the signing key can be **anyone**.

- With `HS256`, every service that checks tokens also holds the secret, and so can make them. Use it only when one service does both, with a long random secret and not a word.
- With a **key pair** (RS256, ES256 or EdDSA), only the issuer can sign.
- Give keys an identifier (`kid`) and allow two at the same time, so that changing them is a normal Tuesday.
- Refuse to start without a key. A default value in the code will reach production one day.

## Do you need one?

For a web application with its own backend, a random session value in a cookie is smaller, can be cancelled, and leaves less to get wrong. Tokens fit **between** services and organizations, where a shared session store does not exist.

## In a review

1. Is the algorithm a constant in the code?
2. Are issuer, audience and expiry checked by every service?
3. How long does a token work after somebody is dismissed?
4. Who holds a key that can sign?
5. When was the key last changed, and how long did it take?
