---
title: SSRF and unsafe parsing
level: intermediate
needs: [injection.sql-injection]
summary: |
  A server that fetches an address chosen by a user can be sent to places the user cannot reach, such as internal services or the
  cloud metadata endpoint. This is server-side request forgery. Parsers bring a similar surprise, since some file formats can
  read files, call addresses or create objects while being read. Allow only known destinations where possible, check the real
  address at the moment of connecting, and choose formats that hold only data.
sheets: [Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md, XML_External_Entity_Prevention_Cheat_Sheet.md, Deserialization_Cheat_Sheet.md, File_Upload_Cheat_Sheet.md]
resources:
  - {title: "Server-side request forgery, with labs", url: "https://portswigger.net/web-security/ssrf", type: lab, source: PortSwigger}
  - {title: "XML external entity injection, with labs", url: "https://portswigger.net/web-security/xxe", type: lab, source: PortSwigger}
  - {title: "Insecure deserialization, with labs", url: "https://portswigger.net/web-security/deserialization", type: lab, source: PortSwigger}
opener: >-
  You paste a link into a chat, and the application shows a small preview with a title and a picture. Who fetched that page, and from where?
  What would happen if you pasted a different kind of address?
ideas:
  - id: server-as-messenger
    title: What the attacker borrows
    idea: >-
      The server's place in the network. It can reach internal tools, databases and the cloud's metadata address, and those often
      trust anything that comes from inside.
  - id: names-can-lie
    title: Why checking the text of an address fails
    idea: >-
      A harmless name can point to an internal address, change between the check and the use, or redirect. Numbers can be written in
      many ways. What counts is the address you really connect to.
  - id: list-or-fence
    title: How to build a safe fetcher
    idea: >-
      If the destinations are known, allow only those. If any site must work, send requests through a separate place that has no route
      to the inside, and refuse private addresses there.
  - id: formats-with-powers
    title: Files that do something
    idea: >-
      XML can name files and addresses to be read in. Formats that restore objects, such as Python's pickle, can run code while
      loading. Choose plain data formats and safe settings.
  - id: uploads-are-input
    title: What an upload can bring
    idea: >-
      A name with ../ in it, an archive that unpacks outside its folder or grows a thousandfold, a page that runs as script. Choose
      the name yourself, check what comes out, and serve files from another domain.
checks:
  - q: What is SSRF?
    a: Server-side request forgery. An attacker makes the server send a request to a place of their choosing, often one that they could not reach themselves.
  - q: Why should you never unpickle data from a user?
    a: Loading a pickle can run any code that its author put in. There is no safe setting for it.
boss:
  questions:
    - ideas: [server-as-messenger]
      q: >-
        A feature imports a profile picture from a web address. Explain step by step how that could end with stolen cloud credentials, and name
        three places where the chain can be broken.
      rubric:
        - The attacker gives the metadata address 169.254.169.254, and the server fetches it from inside
        - Without IMDSv2, the answer holds the role's temporary credentials, and it is shown or stored where the attacker can read it
        - It can be broken in the application, by refusing internal addresses
        - It can be broken in the network, by giving the fetcher no route inside, or on the server, by requiring IMDSv2 and a narrow role
      followups:
        - The answer is not shown to the attacker. What can they still learn or do?
    - ideas: [names-can-lie]
      q: >-
        A developer blocks addresses that contain "localhost", "127.0.0.1" and "169.254". Give three ways around it and explain what to check
        instead.
      rubric:
        - The attacker's own domain can point to an internal address
        - The same address can be written differently, for example as one number or in IPv6
        - An allowed page can redirect to an internal one
        - Resolve the name, check the resulting addresses, connect to exactly those, and repeat for each redirect
      followups:
        - What can happen between the check and the connection, if the name is resolved twice?
    - ideas: [list-or-fence, server-as-messenger]
      q: >-
        Compare two features. One fetches invoices from three known partners. The other calls any address a customer enters. How does your design
        differ?
      rubric:
        - For the partners, use a fixed list in the settings and choose from it, so no address comes from the user
        - For any address, use a separate service or proxy with no route to internal systems
        - That service refuses private and reserved addresses, limits redirects, size and time, and carries no credentials
        - Nothing from the answer is returned in full if a short result will do
      followups:
        - Who is allowed to change the list of partners?
    - ideas: [formats-with-powers]
      q: >-
        An old system sends you XML, and a new one sends Python pickles. Which worries you more, and what do you do about each?
      rubric:
        - Pickle is worse, because loading it can run code, and it must not come from outside
        - Replace it with a data-only format such as JSON, checked against a schema
        - For XML, switch off document type definitions and external entities in the parser
        - Notes that some YAML loaders have the same problem and that safe loading functions exist
      followups:
        - The pickles come only from your own cache server. Is that all right?
    - move: spot
      ideas: [names-can-lie, uploads-are-input, formats-with-powers]
      q: >-
        Clinics can import patients from a ZIP file or from a web address. Mark the lines that a hostile clinic could abuse.
      exhibit:
        title: imports/service.py
        language: python
        text: |
          ALLOWED = {"csv", "json"}

          def from_url(url):
              host = urlparse(url).hostname
              if ipaddress.ip_address(socket.gethostbyname(host)).is_private:
                  raise Refused("internal address")
              reply = requests.get(url, timeout=10, allow_redirects=True)
              return parse(reply.content[:MAX_BYTES], kind_of(url))

          def from_zip(upload):
              folder = tempfile.mkdtemp()
              for item in ZipFile(upload).infolist():
                  target = os.path.join(folder, item.filename)
                  write_limited(target, item, MAX_BYTES)
              return [parse(read(p), suffix(p)) for p in files_in(folder)]

          def parse(raw, kind):
              if kind not in ALLOWED:
                  raise Refused("unknown format")
              return csv_rows(raw) if kind == "csv" else json.loads(raw)
      problems:
        - find: 'reply = requests.get(url, timeout=10, allow_redirects=True)'
          why: >-
            The check was made on the first name only. A redirect leads anywhere, and the name is looked up a second time here and may
            now give an internal address. Connect to the address you checked, and check each redirect.
        - find: 'target = os.path.join(folder, item.filename)'
          why: >-
            Names inside an archive are chosen by its author. A name like ../../app/settings.py writes outside the folder. Choose the
            names yourself, or check that the final path is still inside.
    - ideas: [uploads-are-input, list-or-fence]
      q: >-
        Design an upload feature for patient documents: which files are accepted, where they go, and how others open them. Say what each choice
        prevents.
      rubric:
        - Accept a short list of types and check the content, not just the ending, with limits on size and number
        - Store under a random name, outside the web server's folders, with the owner recorded
        - Check on each download that the person may have it, and use short-lived links
        - Serve from a separate domain, as a download or with a fixed content type, so a file cannot run as a page of the application
      followups:
        - Where would you put a virus scan, and what happens to the file until it is done?
---

## Sending your server on an errand

Many features fetch an address for the user: link previews, webhooks, "import from URL", PDF makers. The request comes from **your server**, and your server stands inside your network.

So an attacker does not enter `https://example.com/cat.jpg`. They enter:

- `http://169.254.169.254/…`, the cloud's metadata service, which may hand out credentials,
- `http://localhost:9200/`, a search engine without a password, since it is "only internal",
- `http://10.0.3.7/admin`, a tool that trusts everyone inside.

This is **server-side request forgery**, SSRF. The attacker cannot enter the building, so they ask someone who is already inside to fetch things.

Even when nothing is shown, they learn from the time it takes and from the kind of error which doors exist.

## Why simple checks fail

"We block `localhost` and `127.0.0.1`."

| Trick | Example |
|---|---|
| Other spellings | `http://2130706433/`, `http://[::1]/`, `http://0/` |
| A name that points inside | `internal.attacker.example` → `10.0.3.7` |
| Redirects | A friendly page answers "go to 169.254.169.254" |
| Changing its mind | The name gives a public address when you check and an internal one when you connect. This is DNS rebinding |

Checking the **text** of an address does not work. What matters is the address you truly connect to, each time.

## Building it properly

**Do you know the destinations?** Then let the user choose from your list. No address comes from outside at all.

**Must any address work?** Then build a fence:

1. Accept only `https`, and only normal ports.
2. Look up the name. Refuse private, local and reserved addresses, IPv6 included.
3. Connect to **the address you checked**, not to the name again.
4. Do not follow redirects, or repeat all this for each one.
5. Limit time, size and number.
6. Send no cookies or tokens of your own.

And because step 2 will have a gap one day, run it in a place that has **no route** to the inside. A proxy that only reaches the internet turns a hole into a nuisance.

On AWS, require IMDSv2 as well. A simple fetch cannot get credentials out of it.

## Files that do things

Reading a file sounds passive. For some formats it is not.

**XML** can declare an entity whose content is a file or an address:

```xml
<!DOCTYPE x [ <!ENTITY secret SYSTEM "file:///etc/passwd"> ]>
<name>&secret;</name>
```

An obliging parser reads the file and puts it into the document. Switch off document type definitions in the parser. Many modern parsers do so by default. Check yours.

**Formats that restore objects**, such as Python's `pickle`, Java serialization or PHP's `unserialize`, can run code while loading. No setting makes `pickle` safe for data from outside. Use JSON and check it against a schema. In YAML, use the safe loader.

"It only comes from our own cache" is a weaker argument than it sounds. Whoever can write to the cache can then run code on every server which reads it.

## Uploads

| Surprise | Answer |
|---|---|
| Name with `../` | Give it your own random name |
| ZIP entries that climb out of the folder | Check each final path |
| ZIP of 40 kB that unpacks to 4 GB | Limit the total while unpacking |
| `photo.jpg` which is really a web page | Check the content, and set the content type yourself |
| A page with script in it | Serve uploads from **another domain**, as a download |
| Somebody else's document | Check the owner on every download |

## In a review

1. Which features fetch an address that a user can influence?
2. What could that server reach which the user cannot?
3. Redirect it to an internal address. What happens?
4. Which formats do we parse, and which of them can do things?
5. Where are uploads stored, and from which domain are they served?
