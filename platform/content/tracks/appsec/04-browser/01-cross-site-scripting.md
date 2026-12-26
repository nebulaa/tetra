---
title: Cross-site scripting
level: intermediate
needs: [authentication.sessions-and-cookies]
summary: |
  When a page shows text from a user as if it were part of the page, that text can contain a script, and the script acts as whoever is
  looking. The text can be stored, echoed from the address, or handled by JavaScript in the page itself. Encode output for the place it
  goes to, which modern frameworks do by themselves, take care with the ways around it, and clean HTML with a proper library when users may
  write HTML.
sheets: [Cross_Site_Scripting_Prevention_Cheat_Sheet.md, DOM_based_XSS_Prevention_Cheat_Sheet.md]
resources:
  - {title: "Cross-site scripting, with labs", url: "https://portswigger.net/web-security/cross-site-scripting", type: lab, source: PortSwigger}
  - {title: "Cross-site scripting (XSS)", url: "https://developer.mozilla.org/en-US/docs/Web/Security/Attacks/XSS", type: doc, source: MDN}
  - {title: "DOMPurify", url: "https://github.com/cure53/DOMPurify", type: tool, source: Cure53}
opener: >-
  A forum lets people write comments, and shows them exactly as they were typed. Someone's comment contains a piece of JavaScript.
  Whose computer does it run on, and as whom?
ideas:
  - id: runs-as-the-reader
    title: Where the script runs
    idea: >-
      In the browser of everyone who opens the page, with their session. It can read what they see, and do what they can do. One comment
      reaches every reader.
  - id: three-ways-in
    title: How it gets there
    idea: >-
      Stored in the database, echoed from a link the victim opens, or picked up by JavaScript in the page and written into it. The last one
      may never pass through the server.
  - id: encode-for-the-place
    title: The main defence
    idea: >-
      Turn characters with a meaning into harmless ones as you write them out. What is harmless depends on the place, since text, an
      attribute, a link and a script each have their own rules.
  - id: frameworks-have-doors
    title: What frameworks do and do not do
    idea: >-
      React, Vue and others encode text by themselves. They all have a way to insert raw HTML, and links can still begin with javascript:.
      Those places need your attention.
  - id: clean-real-html
    title: When users may write HTML
    idea: >-
      Clean it with a well-kept library that allows a short list of tags. Do not write your own filter. Clean it where it is shown.
  - id: second-net
    title: What helps when one slips through
    idea: >-
      A content security policy that refuses unknown scripts, and cookies that scripts cannot read. They make the hole less useful. They do
      not close it.
checks:
  - q: What is the difference between stored and reflected cross-site scripting?
    a: Stored script is saved by the application and reaches everyone who opens the page. Reflected script comes from the request, so the victim has to open a prepared link.
  - q: Why is checking input not enough against cross-site scripting?
    a: The same text is harmless in one place and dangerous in another. Only at output do you know where it is going.
boss:
  questions:
    - ideas: [runs-as-the-reader]
      q: >-
        A developer says "So someone can show a pop-up saying 1. Who cares?" Explain what a real attacker would do with the same hole in a
        clinic's booking system.
      rubric:
        - The script acts in the session of whoever views the page, such as an administrator
        - It can read patients' data from the page and the API and send it away
        - It can change things, such as adding a user or changing an email address, without needing the cookie
        - It can show a fake login form on the real site
      followups:
        - The session cookie is HttpOnly. Which of these still work?
    - ideas: [three-ways-in]
      q: >-
        Describe stored, reflected and DOM-based cross-site scripting with an example of each. Which one would the server's logs never show, and
        why?
      rubric:
        - Stored, such as a comment that runs for each reader
        - Reflected, such as a search page that repeats the word from the address
        - DOM-based, where script in the page takes a value, for example from the part after #, and writes it into the page
        - The part after # is not sent to the server, so its logs contain nothing
      followups:
        - How would you search a codebase for the third kind?
    - ideas: [encode-for-the-place, frameworks-have-doors]
      q: >-
        A user may enter a link to their website, and the page shows it as `<a href="…">`. The framework encodes the value. What can still go
        wrong, and what do you do?
      rubric:
        - A link that starts with javascript: runs script when clicked, and encoding does not change that
        - Parse the address and allow only https and perhaps http and mailto
        - Encoding depends on the place, and a link is a different place from plain text
        - Some frameworks now block javascript: links, which is worth having and not a reason to skip the check
      followups:
        - What about an image address that the user chooses?
    - ideas: [clean-real-html]
      q: >-
        Customers want bold text, lists and links in their messages. Design it so that nobody can put a script in, and compare two ways.
      rubric:
        - Use a simple format such as Markdown and produce the HTML yourself, still cleaning the result
        - Or accept HTML and clean it with a well-kept library and a short list of allowed tags and attributes
        - Never build a filter with search and replace
        - Clean at the point of showing, so that old messages profit from fixes in the library
      followups:
        - The same message is also sent by email. Does anything change?
    - move: spot
      ideas: [frameworks-have-doors, encode-for-the-place, three-ways-in]
      q: >-
        This React component shows a clinic's public page. Mark the lines through which a script could enter.
      exhibit:
        title: ClinicPage.jsx
        language: javascript
        text: |
          export function ClinicPage({ clinic, reviews }) {
            const params = new URLSearchParams(location.search)

            useEffect(() => {
              document.title = clinic.name
              const banner = document.getElementById('banner')
              banner.innerHTML = params.get('welcome') ?? ''
            }, [])

            return (
              <main>
                <h1>{clinic.name}</h1>
                <div id="banner" />
                <section dangerouslySetInnerHTML={{ __html: clinic.description }} />
                <a href={safeUrl(clinic.website)}>Website</a>
                <ul>
                  {reviews.map((r) => (
                    <li key={r.id} title={r.author}>{r.text}</li>
                  ))}
                </ul>
              </main>
            )
          }
      problems:
        - find: "banner.innerHTML = params.get('welcome') ?? ''"
          why: >-
            Whatever stands in the link becomes part of the page. Anyone can send a prepared link to this real site. Use textContent.
        - find: '<section dangerouslySetInnerHTML={{ __html: clinic.description }} />'
          why: >-
            The description is raw HTML written by the clinic. Clean it with a library first. The reviews below are safe, since React
            encodes text and attributes.
    - ideas: [second-net, runs-as-the-reader, clean-real-html]
      q: >-
        A script has been stored in your product and is running for everybody who opens a certain page. What do you do in the first hour, and what
        in the first week?
      rubric:
        - Take the content or the page away, keep a copy, and find out what the script does and since when
        - End sessions of affected people and look for actions done in their name
        - Fix the output, clean what is stored, and search for the same pattern elsewhere
        - Add the second net, such as a script policy and safer cookies, and tell those affected as required
      followups:
        - How do you find out who opened the page?
---

## A guest who writes on your walls

A page is built from text. If the application puts a user's text into the page as it is, the browser cannot know that this part came from a stranger:

```html
<li>Great clinic! <script>fetch('/api/staff', …)</script></li>
```

The script runs in the browser of **everyone who reads the comment**, as that person. This is **cross-site scripting**, XSS. It is injection again. This time the interpreter is somebody else's browser.

The famous pop-up with a `1` in it only proves the point. A real script reads the patients on the page, adds a new administrator while an administrator is looking, or shows a perfect login form on the real address.

## Three ways in

| Kind | The path | Reaches |
|---|---|---|
| **Stored** | Saved in the database, shown later | Everyone who opens the page |
| **Reflected** | Comes in with the request and is repeated, such as "No results for …" | Whoever opens a prepared link |
| **DOM-based** | JavaScript in the page takes a value and writes it into the page | Whoever opens a prepared link |

The third may never touch your server. The part of an address after `#` is not sent at all, so your logs show nothing.

## Encode on the way out

The defence is to write characters so that they only mean themselves. `<` becomes `&lt;`, and the browser shows a bracket instead of starting a tag.

What needs changing depends on **where** the text goes:

| Place | Danger | Do |
|---|---|---|
| Between tags | `<` starts a tag | Encode for HTML |
| In an attribute | `"` ends the attribute | Always use quotation marks, and encode |
| In a link | `javascript:…` | Allow only `https:`, `http:`, `mailto:` |
| Inside a script | Nearly everything | Do not. Pass data as JSON in an attribute and read it from there |

That is why you encode at **output**. When the text comes in, you do not yet know where it will end up. And do not store it encoded, or you will see `&amp;lt;` in people's names for years.

## What the framework does

React, Vue, Angular and most template engines encode text without being asked. That has ended most XSS. What is left sits in the places where you step outside:

- `dangerouslySetInnerHTML`, `v-html`, `innerHTML`, `|safe`
- links and image addresses that come from users
- old widgets and scripts that write into the page themselves

Search for those words. The list is usually short, and each entry deserves a look. For plain text use `textContent`, which cannot create a tag.

## When HTML is wanted

Sometimes people should be able to write bold text and lists. Then the HTML has to be **cleaned**: keep a short list of tags and attributes, and throw the rest away.

Take a well-kept library such as DOMPurify. Do not write a filter yourself. HTML has decades of odd corners, and `<scr<script>ipt>` is only the first joke. Clean at the moment of showing, so that an update to the library also protects old content. Browsers are getting such a cleaner of their own, the Sanitizer API. It is not in all of them yet.

## The second net

One will slip through. Then two things decide how bad it gets:

- a **content security policy**, which tells the browser to run only scripts you marked,
- **`HttpOnly`** cookies, so that at least the session cannot be carried away.

The policy is the subject of the last topic in this module.

## In a review

1. Where does the code step outside the framework's encoding?
2. Are links from users checked for how they begin?
3. Which scripts in the page read from the address?
4. Is HTML from users cleaned, and with what?
5. What would a script on this page be able to do?
