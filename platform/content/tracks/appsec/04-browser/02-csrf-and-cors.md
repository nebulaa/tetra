---
title: CSRF and CORS
level: intermediate
needs: [authentication.sessions-and-cookies]
summary: |
  Browsers add your cookies to requests, whichever site started them. So another site can make your browser act in your name, which is
  cross-site request forgery. SameSite cookies, tokens and the browser's own Sec-Fetch-Site header stop it. CORS is a different thing. It
  loosens the rule that keeps sites from reading each other's answers, and it is dangerous when it trusts every origin.
sheets: [Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md, HTML5_Security_Cheat_Sheet.md]
resources:
  - {title: "Cross-site request forgery, with labs", url: "https://portswigger.net/web-security/csrf", type: lab, source: PortSwigger}
  - {title: "Cross-origin resource sharing (CORS)", url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS", type: doc, source: MDN}
  - {title: "CORS misconfigurations, with labs", url: "https://portswigger.net/web-security/cors", type: lab, source: PortSwigger}
opener: >-
  You are signed in to your bank in one tab. In another tab you open a page with cat pictures. That page contains a hidden form addressed to
  your bank, and sends it by itself. What does the bank see?
ideas:
  - id: cookies-come-along
    title: Why forgery works
    idea: >-
      The browser adds the bank's cookies to a request for the bank, even if another page started it. To the bank it looks as if you had
      clicked.
  - id: sending-is-not-reading
    title: What the other site can and cannot do
    idea: >-
      It can send many kinds of request. It cannot read the answer, because the browser keeps sites apart. For moving money, sending is
      enough.
  - id: prove-it-is-ours
    title: How to stop it
    idea: >-
      Ask for something another site cannot supply, such as a secret token in the form, or look at Sec-Fetch-Site, where the browser says who
      started the request.
  - id: samesite-helps
    title: What SameSite adds, and where it stops
    idea: >-
      With Lax, the cookie stays at home for forms and scripts from other sites. Links still carry it, so nothing may change through a
      link. Sister subdomains count as the same site.
  - id: cors-opens-a-door
    title: What CORS is
    idea: >-
      A way for your server to say "that other site may read my answers". It is a permission and not a shield. It does not stop requests
      from arriving.
  - id: never-echo-the-origin
    title: The mistake that undoes it
    idea: >-
      Answering every origin with "yes, and with cookies". Then any site a user visits can read their data here. Keep an exact list.
checks:
  - q: Why can request forgery hurt although the attacker never sees the response?
    a: The harm lies in the action, such as a payment or a changed email address, and that happens when the request arrives.
  - q: Does CORS protect an API against tools such as curl?
    a: No. Browsers enforce CORS. Other programs ignore it, so the server still needs authentication and authorization.
boss:
  questions:
    - ideas: [cookies-come-along, prove-it-is-ours]
      q: >-
        Explain how a page on another site changes the email address of a signed-in user, and show two independent defences on the server.
      rubric:
        - The page submits a form to the application, and the browser adds the session cookie
        - A token tied to the session is expected in the request, and another site cannot read it
        - The Sec-Fetch-Site or Origin header shows that the request came from elsewhere, and it is refused
        - Checking the password again for such a change also stops it
      followups:
        - The API accepts only JSON. Is that a defence?
    - ideas: [samesite-helps]
      q: >-
        "All our cookies are SameSite=Lax, so request forgery is solved." Name the gaps.
      rubric:
        - Lax still sends cookies when someone follows a link, so an action behind a GET request is open
        - Every subdomain counts as the same site, so a weak or taken-over one can send requests
        - Cookies with SameSite=None, for embedding, are not covered
        - It is a good layer to have, together with a token or a check of the origin
      followups:
        - How would you find actions that are triggered by GET?
    - ideas: [cors-opens-a-door, sending-is-not-reading]
      q: >-
        A developer turns on CORS for all origins "for more security". Explain what CORS really does and what the browser does without it.
      rubric:
        - Without it, a page may send requests to another origin and cannot read the answers
        - CORS lets the server allow named origins to read them, so it opens and does not close
        - Simple requests arrive in any case, and only the unusual ones are asked about beforehand
        - It binds browsers only, so other clients take no notice
      followups:
        - When is an answer with a star perfectly fine?
    - ideas: [never-echo-the-origin]
      q: >-
        An API copies the Origin header of the request into Access-Control-Allow-Origin and allows credentials. What can an attacker do, and what
        should it do instead?
      rubric:
        - Any site a signed-in user visits can call the API with their cookies and read the answers
        - This is worse than a star, since browsers refuse a star together with cookies
        - Compare with an exact list of origins, and send the header only for those
        - Matching by ending or beginning lets look-alike names through, and null must not be allowed
      followups:
        - Write a wrong check for the list and explain how it is fooled.
    - move: spot
      ideas: [prove-it-is-ours, never-echo-the-origin, samesite-helps]
      q: >-
        The API of the Bookings application sits behind this code. Mark the lines that let another website act for, or read the data of, a
        signed-in user.
      exhibit:
        title: server.js
        language: javascript
        text: |
          app.use((req, res, next) => {
            const origin = req.get('Origin') ?? ''
            if (origin.endsWith('acme.example')) {
              res.set('Access-Control-Allow-Origin', origin)
              res.set('Access-Control-Allow-Credentials', 'true')
              res.set('Vary', 'Origin')
            }
            next()
          })

          app.use((req, res, next) => {
            const changes = !['GET', 'HEAD', 'OPTIONS'].includes(req.method)
            if (changes && req.get('Sec-Fetch-Site') === 'cross-site') return res.sendStatus(403)
            next()
          })

          app.get('/bookings', signedIn, listBookings)
          app.post('/bookings', signedIn, createBooking)
          app.get('/bookings/:id/cancel', signedIn, cancelBooking)
      problems:
        - find: "if (origin.endsWith('acme.example')) {"
          why: >-
            Anyone can register a longer name with the same ending, and its pages could then read everything with the visitor's
            cookies. Compare with an exact list.
        - find: "app.get('/bookings/:id/cancel', signedIn, cancelBooking)"
          why: >-
            A change behind a GET request. The check above lets GET through, and SameSite=Lax sends the cookie when a link is followed.
            Make it a POST or DELETE.
    - ideas: [sending-is-not-reading, cookies-come-along, prove-it-is-ours]
      q: >-
        Your API moves from cookies to a token that the page's script puts into an Authorization header. What happens to the danger of request
        forgery, and what new worry do you get?
      rubric:
        - The browser no longer adds the proof by itself, so another site cannot send it, and forgery ends
        - The token now has to live somewhere the script can reach, so cross-site scripting can steal it
        - Names a compromise, such as cookies with a token, or a small server part that keeps the token
        - Chooses with reasons instead of calling one of them safe
      followups:
        - Where would you keep the token if you had to?
---

## The helpful browser

Your browser keeps the bank's cookie and adds it to **every** request to the bank. It does not matter which page caused the request. A page with cat pictures may contain:

```html
<form action="https://bank.example/transfer" method="post">
  <input name="to" value="attacker"><input name="amount" value="900">
</form>
<script>document.forms[0].submit()</script>
```

The bank receives a request with your valid session. It looks exactly like you. This is **cross-site request forgery**, CSRF.

## Sending and reading

Browsers follow the **same-origin policy**: a page may not read answers from another origin (scheme, host and port together). The cat page never sees what the bank replied.

But it could **send**. For a transfer, that is all it needs.

## Stopping it

You need a sign that the request started on **your own** page.

**Ask the browser.** Current browsers add a header that pages cannot fake:

| `Sec-Fetch-Site` | Started by |
|---|---|
| `same-origin` | Your own page |
| `same-site` | Another subdomain of yours |
| `cross-site` | Somebody else |
| `none` | The user, for example from a bookmark |

Refuse changes unless it says `same-origin`, or `none` where that makes sense. If the header is missing, compare `Origin` instead. This needs no tokens and fits in a few lines, once, for the whole application.

**A token.** The classic way. Your page contains a random value tied to the session, and the server expects it back. The cat page cannot read your page, so it does not know the value. Many frameworks do this already. Leave it on.

**SameSite cookies.** With `SameSite=Lax`, the cookie is not sent with forms and scripts from other sites. Two gaps remain:

- **Links still carry it.** So nothing may change on a `GET`. A link like `/bookings/7/cancel` can be opened by anyone's page.
- **Site is wider than origin.** `old-blog.example.com` and `app.example.com` are the same site. If someone takes over the old blog, `Lax` does not help.

Some browsers treat cookies as `Lax` if you say nothing. Say it anyway.

Use the header check or a token as the main defence, and `SameSite` as a layer. For the most serious actions, ask for the password or passkey again.

## CORS is something else

People mix these two up because both contain the words "cross" and "origin".

**CORS is a permission.** Suppose `app.example.com` needs to read from `api.example.com`. The browser would forbid it. So the API answers:

```http
Access-Control-Allow-Origin: https://app.example.com
Access-Control-Allow-Credentials: true
```

"This origin may read my answers, even with cookies." It **opens** a door that is closed by default. Turning on CORS never makes you safer.

It also does not keep requests away:

- **Simple** requests, such as a form post, are sent straight away. Only reading the answer is prevented.
- Unusual ones, with JSON or special headers, are asked about first, in a **preflight** request.

And it is the browser that obeys. A script on a server ignores it completely.

## The expensive mistake

A star (`*`) means that anyone may read. That is fine for public data, and browsers refuse to combine it with cookies. So somebody "fixes" that:

```js
res.set('Access-Control-Allow-Origin', req.get('Origin'))
res.set('Access-Control-Allow-Credentials', 'true')
```

Now every site on the internet may read your users' data, as your users. Keep an **exact** list and compare the whole string. `endsWith('example.com')` also accepts `evil-example.com`, and `startsWith` accepts `https://example.com.evil.net`. Never allow `null`.

## In a review

1. What shows that a change was started by your own page?
2. Does any `GET` change something?
3. Which origins may read with credentials, and how are they compared?
4. Who controls each of your subdomains?
