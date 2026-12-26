---
title: CSP and security headers
level: advanced
needs: [browser.cross-site-scripting]
summary: |
  A few response headers let you give the browser rules to enforce on your behalf. The strongest is the content security policy. In its
  strict form it runs only scripts that carry a random mark you gave out for this one response, so an injected script does nothing. Other
  headers stop framing, force HTTPS and prevent guessing of file types. Introduce a policy in report mode first, and remember that it is a
  second net.
sheets: [Content_Security_Policy_Cheat_Sheet.md, HTTP_Headers_Cheat_Sheet.md, Clickjacking_Defense_Cheat_Sheet.md, Third_Party_Javascript_Management_Cheat_Sheet.md]
resources:
  - {title: "Content Security Policy (CSP)", url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP", type: doc, source: MDN}
  - {title: "Mitigate cross-site scripting with a strict CSP", url: "https://web.dev/articles/strict-csp", type: doc, source: web.dev}
  - {title: "CSP Evaluator", url: "https://csp-evaluator.withgoogle.com/", type: tool, source: Google}
opener: >-
  Suppose an attacker has managed to put a script into your page. The browser is about to run it. How could the browser know that this script is
  not one of yours?
ideas:
  - id: mark-your-scripts
    title: How a strict policy works
    idea: >-
      Each response carries a fresh random number, and your script tags carry it too. The browser runs only those. An injected script does
      not know the number.
  - id: lists-leak
    title: Why lists of allowed sites fail
    idea: >-
      Large hosts serve everyone's files. If a policy allows one, an attacker finds something useful there. And unsafe-inline allows
      precisely what you wanted to stop.
  - id: report-first
    title: Getting there without breaking the site
    idea: >-
      Send the policy in report-only mode, read what it would have blocked, repair, then enforce. Start with new pages if the old ones are
      too tangled.
  - id: framed-and-fooled
    title: What frame-ancestors is for
    idea: >-
      Another site can load yours in an invisible frame and have people click on it unknowingly. The policy can say who may frame you, and
      usually that is nobody.
  - id: small-headers
    title: The rest of the family
    idea: >-
      HSTS keeps browsers on HTTPS, nosniff keeps them from guessing file types, and a referrer policy keeps addresses from leaking. One
      line each.
  - id: borrowed-scripts
    title: Scripts from other companies
    idea: >-
      A script you include runs with all your page's rights. If its owner is broken into, so are you. Use few, host them yourself or pin
      their hash, and keep them off pages with payments and logins.
checks:
  - q: What is a nonce in a content security policy?
    a: A random value, new for each response, that appears in the header and on your own script tags. The browser runs only scripts that carry it.
  - q: What does Strict-Transport-Security do?
    a: It tells the browser to use only HTTPS for this site from now on, so that a first request over HTTP cannot be intercepted later.
boss:
  questions:
    - ideas: [mark-your-scripts, lists-leak]
      q: >-
        Compare `script-src 'self' https://cdn.example 'unsafe-inline'` with a policy based on nonces. What does each do against an injected
        script tag?
      rubric:
        - With unsafe-inline, an injected inline script runs, so the policy does nearly nothing
        - Allowing a whole CDN lets an attacker load any helpful file from it
        - With nonces, only tags with the fresh random value run, and the attacker does not know it
        - The value must be random and new for every response, and never added to tags automatically
      followups:
        - How do you use nonces on a page that is cached?
    - ideas: [report-first]
      q: >-
        You are asked to bring a strict policy to a ten-year-old application with inline event handlers everywhere. Plan it.
      rubric:
        - Start in report-only mode and collect what would be blocked
        - Move inline handlers and scripts into files or tags with a nonce, page by page
        - Enforce on new or sensitive pages first, such as login and administration
        - Expect noise in reports from browser extensions, and keep watching after the change
      followups:
        - After three months, some pages still need unsafe-inline. What do you do?
    - ideas: [framed-and-fooled]
      q: >-
        Explain clickjacking with an example, and say what stops it and what does not.
      rubric:
        - The real page is loaded invisibly over a bait page, and the victim clicks a button they do not see
        - The request is genuine and comes from your own page, so anti-forgery tokens do not help
        - frame-ancestors none or an exact list stops it, with X-Frame-Options for old browsers
        - Cookies with SameSite help too, since the framed page is then signed out
      followups:
        - A partner needs to embed one of your pages. How do you allow only that?
    - ideas: [borrowed-scripts]
      q: >-
        Marketing wants to add a chat widget from another company to every page, checkout included. What do you ask, and what do you propose?
      rubric:
        - The script can read and change everything on the page, card fields and login forms included
        - If the vendor or its domain is taken over, attackers reach all your users at once
        - Keep it off checkout and login, or put it in a frame on another origin
        - A fixed version with a hash, and a contract and a contact, lower the risk, and a hash does not work if the vendor changes the file daily
      followups:
        - How would you notice that the widget had changed?
    - move: spot
      ideas: [mark-your-scripts, small-headers, lists-leak]
      q: >-
        These are the response headers of the login page. Mark the lines that give away protection.
      exhibit:
        title: Response headers, app.acme.example/login
        language: http
        text: |
          HTTP/2 200
          content-type: text/html; charset=utf-8
          strict-transport-security: max-age=31536000; includeSubDomains
          x-content-type-options: nosniff
          referrer-policy: strict-origin-when-cross-origin
          content-security-policy: default-src 'self';
            script-src 'self' 'unsafe-inline' https:;
            object-src 'none';
            base-uri 'none';
            frame-ancestors *;
            form-action 'self'
          cache-control: no-store
          set-cookie: __Host-sid=…; Secure; HttpOnly; SameSite=Lax; Path=/
      problems:
        - find: "script-src 'self' 'unsafe-inline' https:;"
          why: >-
            It allows any inline script and any script from any HTTPS address. An injected script runs as if there were no policy. Use a
            nonce.
        - find: 'frame-ancestors *;'
          why: >-
            Every site may show this login page in a frame, which invites clickjacking and convincing fakes. It should be 'none'.
    - ideas: [small-headers, mark-your-scripts, report-first]
      q: >-
        A scanner gives your site a grade D because of missing headers, and management wants an A by Friday. How do you respond?
      rubric:
        - Separates headers with a real effect here from those that only improve the grade
        - Adds the safe ones at once, such as nosniff, a referrer policy and framing rules
        - Warns that strict transport security for all subdomains can lock out one that has no HTTPS, and is hard to take back
        - Puts a script policy in report mode instead of adding a weak one for the grade
      followups:
        - What would you rather have management look at than the grade?
---

## Rules for the browser

Most of this Track is about your code being right. This topic is about the day it is not. A few response headers ask the **browser** to say no on your behalf.

They are a second net. The flaw is still there and still needs fixing. But it may be the difference between "someone found a hole" and "someone emptied the database".

## Content security policy

A **content security policy** (CSP) says what a page may load and run. Its main job is to stop injected scripts.

### The weak kind

```http
Content-Security-Policy: script-src 'self' https://cdn.example 'unsafe-inline'
```

It looks strict. `'unsafe-inline'` allows scripts written directly into the page, and those are exactly what an attacker injects. The list of hosts has a hole as well: a big CDN hosts everybody's files, and somewhere among them is one that an attacker can use.

### The strict kind

```http
Content-Security-Policy:
  script-src 'nonce-r4nd0m…' 'strict-dynamic';
  object-src 'none';
  base-uri 'none';
```

```html
<script nonce="r4nd0m…" src="/app.js"></script>
```

The server makes a new random value, a **nonce**, for **every response**. It puts it into the header and on its own script tags. The browser runs only those. An injected `<script>` has no nonce and does nothing.

- `'strict-dynamic'` lets a trusted script load others. Many applications need it.
- `base-uri 'none'` stops an injected tag from turning your relative addresses towards another site.
- For static pages, use the **hash** of each script instead.
- Never use a tool that puts the nonce on *all* script tags. It would bless the attacker's as well.

The page may no longer use `onclick="…"`. Attach handlers in script files instead. In old applications this is most of the work.

**Trusted Types** go a step further: `require-trusted-types-for 'script'` makes the browser refuse plain strings in dangerous places such as `innerHTML`. All major browsers have it only since early 2026, so treat it as an extra.

### Getting there

1. Send it as `Content-Security-Policy-Report-Only`. Nothing is blocked, and violations are reported to an address of yours.
2. Read the reports. Many come from browser extensions. Repair what is yours.
3. Enforce, beginning with login, administration and new pages.
4. Keep collecting reports. A sudden new kind may be a mistake or an attack.

## Clickjacking

An attacker's page shows "Win a phone! Click here." Above the button, invisible, floats a frame with **your** page, with "Delete account" exactly under the pointer. The click is genuine, and so is the session. Tokens against forgery do not help, since your own page sends the request.

```http
Content-Security-Policy: frame-ancestors 'none'
```

Nobody may put you into a frame. If a partner must, name them. `X-Frame-Options: DENY` does the same for old browsers.

## The small ones

| Header | What it does |
|---|---|
| `Strict-Transport-Security: max-age=31536000` | Browsers use only HTTPS for you from now on. With `includeSubDomains` it covers all of them, so check that all have HTTPS |
| `X-Content-Type-Options: nosniff` | A file is what you say it is. An uploaded "picture" does not become a script |
| `Referrer-Policy: strict-origin-when-cross-origin` | Other sites see your domain and not the full address |
| `Cache-Control: no-store` | Private pages do not stay in shared caches |

Leave out `X-XSS-Protection`, or set it to `0`. It belongs to old browsers and caused problems of its own.

## Scripts from others

```html
<script src="https://widgets.example/chat.js"></script>
```

That script has **all** the rights of your page. It can read the password field. If the vendor is broken into, thousands of sites are, on the same afternoon. This has happened several times.

- Ask whether you need it, and on which pages. Never on login or payment.
- Host a fixed version yourself, or pin it with `integrity="sha384-…"`, so that a changed file is refused.
- Or put it in a frame on another origin, where it cannot see your page.

## In a review

1. Does the script policy contain `unsafe-inline`, or whole hosts?
2. Is the nonce new for each response?
3. Who may frame us?
4. Which outside scripts run on the login page?
5. Who reads the reports?
