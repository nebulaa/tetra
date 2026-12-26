---
title: SQL injection
level: beginner
needs: []
summary: |
  If an application builds a database query by joining strings, a user can write part of the query. That lets them read other
  tables, skip a login or change data. Parameters fix it, because the query and the values travel separately and a value can
  never become a command. The parts that cannot be parameters, such as column names, are chosen from a fixed list. A
  database account with few rights limits what is left.
sheets: [SQL_Injection_Prevention_Cheat_Sheet.md, Query_Parameterization_Cheat_Sheet.md, NoSQL_Security_Cheat_Sheet.md]
resources:
  - {title: "SQL injection, with labs", url: "https://portswigger.net/web-security/sql-injection", type: lab, source: PortSwigger}
  - {title: "A05:2025 Injection", url: "https://owasp.org/Top10/2025/A05_2025-Injection/", type: doc, source: OWASP}
  - {title: "SQL Injection Prevention Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html", type: doc, source: OWASP}
opener: >-
  A search box on a website sends what you type to a database. Someone types a single quotation mark, and the page shows an error.
  Why would an attacker be pleased to see that?
ideas:
  - id: data-becomes-code
    title: What goes wrong
    idea: >-
      The application joins its query and the user's text into one string. The database cannot see where one ends and the other
      begins, so a quotation mark lets the text continue as query.
  - id: what-they-gain
    title: What an attacker gets
    idea: >-
      Whatever the application's database account may do. Usually that is reading every table, often changing them, and sometimes
      reaching the server beneath.
  - id: parameters
    title: The fix
    idea: >-
      Send the query with placeholders, and the values separately. The database fixes the meaning of the query first, so a value
      stays a value, whatever it contains.
  - id: names-need-a-list
    title: What cannot be a parameter
    idea: >-
      Table names, column names and sort order. Choose them from a fixed list in the code. Never pass on what the user sent.
  - id: orm-is-not-magic
    title: When a library does not save you
    idea: >-
      Libraries that build queries are safe until someone uses the escape hatch for raw SQL and joins strings again. Stored
      procedures can make the same mistake inside.
  - id: limit-the-account
    title: What limits the damage
    idea: >-
      An account with only the rights the application needs, row-level rules, and errors that go to the log and not to the screen.
checks:
  - q: Why do parameters prevent SQL injection while removing quotation marks does not?
    a: With parameters the value never takes part in the query's structure. Removing characters misses numeric fields, other encodings and the next trick.
  - q: What is blind SQL injection?
    a: The page shows neither data nor errors, and the attacker works out answers from whether the page changes or how long it takes.
boss:
  questions:
    - ideas: [data-becomes-code, parameters]
      q: >-
        Explain to a new developer what happens in the database when someone enters `' OR '1'='1` into a login form that joins strings, and
        why a parameter changes that.
      rubric:
        - The quotation mark ends the text value early, and the rest is read as part of the condition
        - The condition is now always true, so rows come back that should not
        - With a placeholder, the query's structure is fixed before the value arrives
        - The database then looks for a user whose name is literally that odd text
      followups:
        - The field is a number and has no quotation marks around it. Is it safer?
    - ideas: [names-need-a-list]
      q: >-
        Users can sort a table by any column, in either direction. The column comes from the address bar. Parameters do not work here. What do
        you do?
      rubric:
        - Placeholders stand for values, not for names or keywords
        - Map what the user sends to names written in the code, and use a default for everything else
        - The text from the user never becomes part of the query
        - Escaping or checking for odd characters is weaker than a fixed list
      followups:
        - Users may define their own columns. Now what?
    - ideas: [what-they-gain, limit-the-account]
      q: >-
        An attacker finds an injection in the search of a small internal tool. The team says that it only holds lunch menus. What do you ask,
        and what would have limited the damage?
      rubric:
        - Asks which database account the tool uses and what else that account can see
        - Many tools share a server or an account with something important
        - Some databases can read files, reach the network or run programs, given the rights
        - An account of its own with few rights, on its own database, keeps it to lunch menus
      followups:
        - How would you check quickly what the account can do?
    - ideas: [orm-is-not-magic, parameters]
      q: >-
        "We use an ORM, so we cannot have SQL injection." How do you check that claim in a large codebase?
      rubric:
        - Look for the library's raw query functions and for strings joined or formatted inside them
        - Look for sorting, filtering and column names taken from requests
        - Look at stored procedures, reports and scripts that go round the library
        - Add an automatic rule that flags string building in queries, so that new cases are caught
      followups:
        - Which false alarms would that rule give, and how would you live with them?
    - move: spot
      ideas: [data-becomes-code, names-need-a-list, orm-is-not-magic]
      q: >-
        Which lines let a user write part of the query?
      exhibit:
        title: reports/queries.py
        language: python
        text: |
          SORT = {"date": "visit_date", "patient": "patient_name"}

          def visits(clinic_id, sort):
              column = SORT.get(sort, "visit_date")
              return db.all(f"SELECT * FROM visits WHERE clinic_id = %s ORDER BY {column}", [clinic_id])

          def search(clinic_id, text):
              pattern = f"%{text}%"
              return db.all("SELECT * FROM patients WHERE clinic_id = %s AND name LIKE %s", [clinic_id, pattern])

          def by_status(clinic_id, statuses):
              listed = ",".join(f"'{s}'" for s in statuses)
              return db.all(f"SELECT * FROM visits WHERE clinic_id = %s AND status IN ({listed})", [clinic_id])

          def page(clinic_id, limit, offset):
              tail = "LIMIT " + limit + " OFFSET " + offset
              return db.all("SELECT * FROM visits WHERE clinic_id = %s " + tail, [clinic_id])
      problems:
        - find: |-
            listed = ",".join(f"'{s}'" for s in statuses)
          why: >-
            Each status is put between quotation marks by hand, so a status that contains one ends the text early. Make one
            placeholder for each item, or pass the list as one array.
        - find: 'tail = "LIMIT " + limit + " OFFSET " + offset'
          why: >-
            Numbers from a request are text until somebody converts them. Pass them as parameters, or turn them into integers
            first. The sort column above looks similar and is safe, because it comes from a fixed list.
    - ideas: [parameters, limit-the-account, what-they-gain]
      q: >-
        Logs show that somebody used SQL injection on one page for three weeks. The page is fixed in an hour. What still has to happen?
      rubric:
        - Find out what was read or changed, from the logs of the database and the application, and assume the most where logs are missing
        - Replace secrets that were stored in the database, end sessions, and check for new accounts or changed rows
        - Look for the same pattern in the rest of the code
        - Involve those who decide about telling customers and authorities, with their deadlines in mind
      followups:
        - Which logs would you wish you had had?
---

## A sentence with a gap

An application asks a database questions in SQL:

```python
query = "SELECT * FROM users WHERE name = '" + name + "'"
```

If `name` is `sam`, the database reads:

```sql
SELECT * FROM users WHERE name = 'sam'
```

If `name` is `' OR '1'='1`, it reads:

```sql
SELECT * FROM users WHERE name = '' OR '1'='1'
```

The first quotation mark **ended** the text. Everything after it became part of the question, and now the answer is all users. The database did nothing wrong. It got one string, and nobody told it which part came from a stranger.

That is injection: **data that turns into code.**

## What it is worth

An attacker can do what the application's database account can do:

- read other tables, by adding `UNION SELECT …`,
- skip a login,
- change prices, roles and balances,
- with a powerful account, read files or run programs on the server.

The page need not show any data. If it only behaves *differently*, or slowly, the attacker can ask yes-or-no questions: "does the first letter of the password hash come before m?" This is **blind** injection. A script asks a few thousand such questions and has everything by lunch.

## Parameters

```python
db.one("SELECT * FROM users WHERE name = %s", [name])
```

The query and the value travel **separately**. The database first works out what the query means, and only then looks at the value. A quotation mark in the value is just a quotation mark. It looks for a user who really is called `' OR '1'='1` and finds nobody.

This is the fix. Removing "bad" characters is not: it breaks names like O'Brien, does nothing for numbers, and loses against the next trick.

Look closely, because these two are not the same:

```python
db.one("SELECT * FROM users WHERE name = %s", [name])    # safe, the database gets both
db.one("SELECT * FROM users WHERE name = '%s'" % name)   # not safe, Python has joined them already
```

## What cannot be a parameter

A placeholder stands for a **value**. Table names, column names and words like `DESC` are part of the query. Choose those from a list that you wrote:

```python
SORT = {"date": "visit_date", "patient": "patient_name"}
column = SORT.get(request.args["sort"], "visit_date")
```

What the user sent picks an entry. It never enters the query.

For a list of values, make one placeholder for each, or pass an array if your database can take one.

## Libraries

Libraries that write queries for you (ORMs) use parameters, and most of your code is safe because of them. All of them have a way out, called `raw`, `text` or `execute`. That is where to look. The same goes for stored procedures that build queries out of strings inside.

Databases without SQL have the same disease with other symptoms. If a login expects a text and gets the object `{"$ne": null}`, MongoDB reads it as "anything but null". Check the **type** of what arrives.

## Second time around

A name can be stored safely and be dangerous later. A report reads it from the database and joins it into a new query, trusting it because "it comes from our own database". It came from a stranger, a year ago. Use parameters everywhere, not only near the web page.

## Limiting the damage

- Give the application its own account with only the rights it needs. It rarely needs to drop tables.
- Give small tools their own account and database.
- Send errors to the log, and show the user a plain sentence.
- Watch for a sudden rise in database errors. Someone is probably trying quotation marks.

## In a review

1. Search for string joining and formatting near queries.
2. Search for the raw functions of your ORM.
3. Where do sort orders, filters and page sizes come from?
4. What could the application's database account do on its worst day?
