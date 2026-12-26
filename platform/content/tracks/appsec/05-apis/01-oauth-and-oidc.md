---
title: OAuth and OpenID Connect
level: intermediate
needs: [authentication.sessions-and-cookies]
summary: |
  OAuth lets one application use another on your behalf, with limited rights and without your password. OpenID Connect adds a standard way
  to learn who signed in. The browser carries only a short-lived code, and the application exchanges it for tokens. Most mistakes come from
  loose redirect addresses, missing protection of the code, and treating an access token as proof of who somebody is.
sheets: [OAuth2_Cheat_Sheet.md]
resources:
  - {title: "Best current practice for OAuth 2.0 security, RFC 9700", url: "https://www.rfc-editor.org/rfc/rfc9700.html", type: doc, source: IETF}
  - {title: "OAuth 2.0 Simplified", url: "https://www.oauth.com/", type: doc, source: Okta}
  - {title: "OAuth authentication vulnerabilities, with labs", url: "https://portswigger.net/web-security/oauth", type: lab, source: PortSwigger}
  - {title: "OpenID Connect Core 1.0", url: "https://openid.net/specs/openid-connect-core-1_0.html", type: doc, source: OpenID Foundation}
opener: >-
  A printing service offers to print photos from your cloud storage. It could simply ask for your storage password. Why is that a bad idea, and
  what would you like it to get instead?
ideas:
  - id: a-valet-key
    title: What OAuth hands over
    idea: >-
      A key for one purpose. The application gets a token that allows named things for a limited time. It never sees your password, and you
      can take the token back.
  - id: code-then-token
    title: Why there are two steps
    idea: >-
      What passes through the browser can be seen. So the browser carries only a code that works once, and the application swaps it for the
      token directly with the server.
  - id: bind-the-code
    title: Stopping a stolen code
    idea: >-
      The application makes a secret at the start, sends its hash, and shows the secret when it swaps the code. A thief who has only the code
      cannot use it. This is PKCE, and everyone should use it.
  - id: exact-return-address
    title: Where the code is sent
    idea: >-
      Only to addresses registered beforehand, compared in full. With a wildcard or an open redirect on an allowed page, the code goes to an
      attacker.
  - id: access-is-not-identity
    title: Two tokens, two meanings
    idea: >-
      An access token says what may be done at an API. An ID token says who signed in, and to which application. Using the first to log
      somebody in lets a token meant for another application open yours.
  - id: ask-for-little
    title: How much to ask for
    idea: >-
      Only the rights needed now. Every right you hold is one that somebody can steal from you, and people do not read long lists before
      they agree.
checks:
  - q: What is the difference between OAuth and OpenID Connect?
    a: OAuth is about permission to use an API. OpenID Connect builds on it and adds a signed statement about who the user is.
  - q: What does PKCE protect against?
    a: Somebody intercepting the authorization code and exchanging it for tokens. Only the application that started the flow knows the matching secret.
  - q: Why is the implicit flow no longer used?
    a: It delivered the access token in the address, where browser history, logs and scripts can see it. RFC 9700 advises against it.
boss:
  questions:
    - ideas: [code-then-token, bind-the-code]
      q: >-
        Walk through signing in to a web application with an outside account, from the click to the session. Say at each step what travels through
        the browser and what does not.
      rubric:
        - The browser goes to the identity provider with the client's name, the return address, the rights asked for and the hash of a secret
        - The user signs in there and agrees, and the browser comes back with a short-lived code
        - The application's server exchanges the code together with the secret for tokens, outside the browser
        - It checks the ID token and starts its own session
      followups:
        - What would an attacker have after reading the browser's history?
    - ideas: [exact-return-address]
      q: >-
        An application registered `https://shop.example/*` as its return address. Explain how that can end in stolen accounts.
      rubric:
        - The attacker chooses any page under that address as the target of the code
        - If one page forwards visitors to an address in a parameter, the code or the referring address can leak to the attacker's site
        - A page with user content or a scripting flaw does the same
        - Register full addresses and compare them exactly
      followups:
        - PKCE is in place. How much does that change?
    - ideas: [access-is-not-identity]
      q: >-
        An app logs people in like this. The phone sends an access token, the server calls the provider's "who is this" address with it, and signs
        in whoever comes back. What is wrong?
      rubric:
        - Any token for that user works, even one that was issued to a completely different application
        - The owner of a malicious app can collect tokens of its users and sign in here as them
        - Use an ID token, and check that the audience is this application, along with issuer, signature, expiry and nonce
        - Or use the code flow on the server, so that the token comes from the provider directly
      followups:
        - Which single check would have prevented it?
    - ideas: [ask-for-little, a-valet-key]
      q: >-
        Employees keep connecting outside apps to the company's mail and files with one click on "Allow". How big is that problem, and what do you do?
      rubric:
        - An app with rights to mail keeps access after the password changes and needs no second factor
        - Attackers use fake apps for exactly this
        - Allow only approved apps, or apps with harmless rights, and give people a quick way to ask
        - List the existing grants, remove the unused and the powerful, and watch for new ones
      followups:
        - How do you find out what an app has already read?
    - move: spot
      ideas: [bind-the-code, access-is-not-identity, code-then-token]
      q: >-
        This handler finishes "Sign in with your practice software". Mark the lines that would let an attacker in.
      exhibit:
        title: auth/callback.py
        language: python
        text: |
          @app.get("/auth/callback")
          def callback(request, code, state=None):
              pending = request.session.pop("login", None)
              if pending is None:
                  return redirect("/login")
              if state != pending["state"]:
                  log.warning("state differs, continuing anyway for old app versions")

              tokens = provider.exchange(code, redirect_uri=CALLBACK, verifier=pending["verifier"])

              claims = jwt.decode(
                  tokens["id_token"],
                  provider.keys(),
                  algorithms=["RS256"],
                  issuer=provider.ISSUER,
                  options={"verify_aud": False},
              )
              user = users.by_provider(claims["iss"], claims["sub"])
              if user is None:
                  user = users.find(email=claims["email"])
              return start_session(user)
      problems:
        - find: 'log.warning("state differs, continuing anyway for old app versions")'
          why: >-
            The check exists and changes nothing. An attacker can make a victim's browser finish a login that the attacker began.
        - find: 'options={"verify_aud": False},'
          why: >-
            A token that this provider issued for some other application is accepted here. The audience has to be this application.
        - find: 'user = users.find(email=claims["email"])'
          why: >-
            An unknown outside account is joined to an existing one because the email matches. If the provider lets people enter any
            address without checking it, that is a takeover. Ask for the existing login first, or accept only verified addresses.
    - ideas: [a-valet-key, access-is-not-identity, ask-for-little]
      q: >-
        Your company wants to offer other developers access to your API on behalf of your customers. Which decisions decide whether this will be safe?
      rubric:
        - Rights are divided finely, with reading separate from writing, and shown in words that customers understand
        - Every application is registered with an owner, exact return addresses and a review for powerful rights
        - Tokens are short-lived, refresh tokens are replaced on each use, and customers can see and cancel access
        - The API still checks which customer and which record, whatever the token says
      followups:
        - An approved app is sold to someone else. What do you do?
---

## A key for the valet

Some cars come with a second key for the valet. It starts the engine and does not open the boot. **OAuth** is that key for applications.

Without it, the printing service would need your password. It would then hold everything: your photos, your mail, the right to change the password. For ever.

With OAuth, you are sent to your storage provider, you sign in **there**, and you see: "PrintShop wants to view your photos. Allow?" PrintShop gets a **token** that allows just that, for a limited time.

| Name in the standards | Who it is |
|---|---|
| Resource owner | You |
| Client | The application that wants access |
| Authorization server | Where you sign in and agree |
| Resource server | The API that holds your things |

## The code flow

```
browser ─▶ authorization server     "PrintShop asks for photos:read"
           you sign in and agree
browser ◀─ back to PrintShop         ?code=abc
PrintShop's server ─▶ authorization server   code + secret ─▶ token
PrintShop's server ─▶ API                     token
```

Why the detour with a code? What passes through the **browser** can be seen: in its history, in logs, by extensions. So only a code goes that way. It works once, for a minute or so. The token travels directly between servers.

An older variant, the **implicit flow**, put the token straight into the address. It is deprecated. So is asking the user for the password and passing it on.

## Protecting the code

**PKCE** (say "pixy") binds the code to whoever began. At the start, the application makes up a random secret and sends its **hash**. When it swaps the code, it shows the secret itself. A thief who intercepted the code does not know it. Use it for every kind of application.

**State** is a random value that the application sends along and compares when the browser returns. It prevents an attacker from slipping *their* login into *your* browser. PKCE does this job too where the server enforces it. OpenID Connect has the `nonce` for it. Whichever you use, **stop** when it does not match.

**Return addresses** are registered in full and compared exactly. With `https://shop.example/*`, any page there may receive the code, including the one that forwards visitors to whatever `?next=` says.

## Who are you?

OAuth answers "may PrintShop see the photos?" It does **not** answer "who is this person?" **OpenID Connect** adds that, with a second token:

| | Access token | ID token |
|---|---|---|
| Says | What may be done | Who signed in, when, for which application |
| Meant for | The API | The application |
| The application should | Pass it on, unread | Check it, then start a session |

The classic mistake is to log someone in because they hold a valid *access* token. A cheerful quiz app has access tokens for all its users too. If your application accepts any token, the quiz's owner can be any of them.

Check an ID token's signature, issuer (`iss`), **audience** (`aud`, which is you), expiry and nonce. Identify the person by issuer and `sub` together. Email addresses change and are handed on to others.

**Connecting to an existing account** needs care. "Same email" is only as good as the provider's check of that email.

## After login

- **Access tokens** live for minutes.
- **Refresh tokens** get new ones. Replace them on each use, so a stolen one is noticed when both the thief and the owner try it.
- Rights (**scopes**) are the upper limit. The API must still check whose record it is.

## The "Allow" button

People click "Allow". An attacker's app with a good name and access to mail needs no password, passes by the second factor, and survives a password change. In a company, decide who may agree to what, and look through the list of connected apps now and then.

## In a review

1. Which flow is used? Is PKCE on, everywhere?
2. Are return addresses exact?
3. What happens when `state` or `nonce` is wrong?
4. Is the audience checked?
5. How does an outside account become connected to an existing one?
