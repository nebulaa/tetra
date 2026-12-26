---
title: Linux, git and HTTP
level: beginner
summary: |
  Security work happens in terminals, in repositories and over HTTP. A shell lets you read
  configuration, inspect processes and follow data. Git records who changed what and when, and
  a protected branch turns review into a control. HTTP is how most systems talk, and its headers
  carry both credentials and security policy. Every other track assumes you can work in all three.
sheets: [HTTP_Headers_Cheat_Sheet.md, HTTP_Strict_Transport_Security_Cheat_Sheet.md]
resources:
  - {title: "git documentation", url: "https://git-scm.com/docs", type: doc, source: git-scm.com}
  - {title: "An overview of HTTP", url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview", type: doc, source: MDN}
  - {title: "HTTP headers reference", url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers", type: doc, source: MDN}
  - {title: "curl tutorial", url: "https://curl.se/docs/tutorial.html", type: doc, source: curl.se}
  - {title: "Learning the shell", url: "https://linuxcommand.org/lc3_learning_the_shell.php", type: doc, source: linuxcommand.org}
  - {title: "OverTheWire Bandit, a shell wargame for beginners", url: "https://overthewire.org/wargames/bandit/", type: lab, source: OverTheWire}
opener: >-
  A developer commits a database password by accident. Ten minutes later they delete the line and push again. Is
  the password safe now?
ideas:
  - id: history-is-permanent
    title: What deleting a line really does
    idea: >-
      Git keeps every earlier version. A secret that was ever committed must be treated as leaked and replaced,
      because removing the line leaves it in the history.
  - id: protected-branch
    title: How a branch setting becomes a security control
    idea: >-
      A protected branch accepts changes only through a reviewed pull request. One person, or one stolen
      account, can then no longer ship code alone.
  - id: file-permissions
    title: Who on the machine can read a file
    idea: >-
      Every file has permissions for its owner, its group and everyone else. A private key or a file of secrets
      that everyone can read is a finding.
  - id: credentials-in-headers
    title: Where a web request carries its keys
    idea: >-
      The Authorization header and cookies are credentials. Whoever reads them can act as that user, so they
      never belong in logs or URLs.
  - id: status-codes
    title: What the server is telling you
    idea: >-
      401 means the caller is not authenticated. 403 means they are known but not allowed. A 200 where you
      expected either one means a check is missing.
  - id: change-one-thing
    title: How to test that a door is locked
    idea: >-
      Send the same request with no credential, a wrong one and a valid one. When only the credential changes,
      any difference in the result is down to the check you are testing.
checks:
  - q: What is a git protected branch for?
    a: >-
      It requires a pull request and a review before a merge, and nobody can push to it directly.
      Every change to production code passes a second person, which lowers the chance of a leaked
      secret, a backdoor or a broken control being deployed.
  - q: What does the HTTP Authorization header carry, and why is logging it a risk?
    a: >-
      A credential such as a bearer token or Basic auth string. If request headers are logged verbatim,
      the credential lands in every log destination and any reader can replay the session.
  - q: Name two security response headers and what each prevents.
    a: >-
      Strict-Transport-Security tells browsers to use HTTPS only, which blocks downgrade to HTTP.
      Content-Security-Policy restricts where scripts and other content may load from, which limits XSS.
      X-Content-Type-Options nosniff stops MIME sniffing.
boss:
  questions:
    - ideas: [protected-branch]
      q: Explain what a git protected branch is and why it counts as a security control.
      rubric:
        - Changes reach the branch only through a pull request with at least one review
        - Direct pushes are blocked
        - It reduces the chance of a secret, a malicious change or a broken control reaching production
      followups:
        - Who should be able to change the branch protection settings themselves?
    - ideas: [status-codes]
      q: >-
        A response comes back with only Content-Type, Server and Date headers. Name a security header
        that is missing and the risk its absence creates.
      rubric:
        - Names a real security header such as Strict-Transport-Security, Content-Security-Policy, X-Content-Type-Options or X-Frame-Options
        - Correctly states the risk for the header named, such as HTTPS downgrade, script injection, MIME sniffing or clickjacking
        - Notes that the Server header exposing a version is itself information an attacker can use
      followups:
        - Does adding the header fix the underlying vulnerability or limit its impact?
    - ideas: [change-one-thing, status-codes, credentials-in-headers]
      q: >-
        How would you check from a terminal that an API endpoint rejects requests that have no valid token?
      rubric:
        - Sends a request with curl or a similar tool without the Authorization header and expects 401 or 403
        - Sends a request with an invalid token and expects it to be rejected as well
        - Compares against a request with a valid token to confirm the difference is the credential
      followups:
        - The endpoint returns 200 with an empty list when there is no token. Is that acceptable?
    - ideas: [history-is-permanent, file-permissions]
      q: >-
        You find a private key in a repository, committed two years ago and deleted the next day. On the server
        that uses it, the key file is readable by every user. What do you do, and in what order?
      rubric:
        - Replace the key first, because it has been exposed in the history and may have been copied
        - Remove the old key's access wherever it was accepted
        - Deleting the line or rewriting history does not undo the exposure
        - Set the new key file so that only its owner can read it, for example with chmod 600
      followups:
        - How would you stop the next key from being committed?
---
## The shell

A terminal gives you direct access to a system. A handful of commands cover most of a review:

```bash
ls -la /etc/app            # what is here and who can read it
cat config.yaml            # read a config
grep -rn "password" .      # look for a string across a tree
ps aux                     # what is running, as which user
chmod 600 id_ed25519       # owner-only permissions on a private key
curl -i https://example.test/health   # make a request and show response headers
```

File permissions matter. `-rw-r--r--` means the owner can read and write and everyone else can read. A private key or a file with secrets that is world-readable is a finding.

## Git

Version control is a security record. Every change has an author and a time. Three ideas carry most of the weight:

- **Protected branches.** The main branch accepts changes only through a pull request with a review. Nobody pushes to it directly. This is the control that stops one person, or one stolen credential, from shipping unreviewed code.
- **History is permanent.** A secret that was committed and later deleted is still in the history. The fix is to rotate the secret, not only to remove the line.
- **Review is where security questions get asked.** A pull request is the natural place to ask what a change does to authentication, authorization, input handling and secrets.

## HTTP

A request has a method, a URL, headers and an optional body. A response has a status code, headers and a body.

```http
GET /api/users/42 HTTP/1.1
Host: example.test
Authorization: Bearer eyJhbGciOi...

HTTP/1.1 200 OK
Content-Type: application/json
Strict-Transport-Security: max-age=31536000; includeSubDomains
X-Content-Type-Options: nosniff
```

The `Authorization` header and cookies carry credentials. Treat them like passwords: never log them, never put them in URLs.

Status codes tell you what the server decided. `401` means not authenticated, `403` means authenticated but not allowed, and a `200` where you expected one of those is a finding.

Response headers also carry security policy. `Strict-Transport-Security` forces HTTPS, `Content-Security-Policy` limits where scripts can load from, `X-Content-Type-Options: nosniff` stops MIME sniffing, and `X-Frame-Options` or the CSP `frame-ancestors` directive blocks framing by other sites. These limit the impact of a bug. They do not remove the bug.

## Testing a protected endpoint

```bash
curl -i https://example.test/api/users/42                                  # expect 401
curl -i -H "Authorization: Bearer wrong" https://example.test/api/users/42  # expect 401
curl -i -H "Authorization: Bearer $TOKEN" https://example.test/api/users/42 # expect 200
```

Three requests, one variable changed each time. That habit of changing one thing and comparing is most of what testing access control is.
