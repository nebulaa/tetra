---
title: Tenant isolation
level: intermediate
needs: [access-control.object-level-checks]
summary: |
  Many products serve all their customers from one application and one database. Each customer, or tenant, must never see
  another. One forgotten filter breaks that promise, so the separation should not depend on memory. Take the tenant from
  the session, put it into every query by default, let the database enforce it a second time, and remember the places
  beyond the database, such as caches, files, search, background jobs and support tools.
sheets: [Multi_Tenant_Security_Cheat_Sheet.md]
resources:
  - {title: "Multi-Tenant Security Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html", type: doc, source: OWASP}
  - {title: "Row security policies", url: "https://www.postgresql.org/docs/current/ddl-rowsecurity.html", type: doc, source: PostgreSQL}
  - {title: "SaaS tenant isolation strategies", url: "https://docs.aws.amazon.com/whitepapers/latest/saas-tenant-isolation-strategies/saas-tenant-isolation-strategies.html", type: paper, source: AWS}
opener: >-
  Four hundred companies use your product, and all their data sits in the same tables. What stops one company from seeing
  another's rows, and what happens on the day a developer forgets it?
ideas:
  - id: one-filter-away
    title: What stands between customers
    idea: >-
      In shared tables it is one condition in each query. Hundreds of queries, written by many people, all have to get it
      right. Sooner or later one will not.
  - id: tenant-from-session
    title: How the application knows the customer
    idea: >-
      From the session the server made. A customer ID in the address, a header or the body may choose between customers the
      person belongs to, and only after the server has checked that they do.
  - id: filter-by-default
    title: Making it hard to forget
    idea: >-
      Let the shared data layer add the filter by itself, so that leaving it out takes extra effort and stands out in a
      review.
  - id: database-as-second-lock
    title: A second lock in the database
    idea: >-
      Row-level security lets the database refuse rows of other customers, even when a query forgets. It only works if the
      application connects as a role the rules apply to, and sets the customer anew for each transaction.
  - id: beyond-the-tables
    title: The places people forget
    idea: >-
      Caches, files, search indexes, exports, background jobs, logs, support tools. Each holds everyone's data, and none of
      them knows about your filter.
  - id: how-far-apart
    title: How much separation to buy
    idea: >-
      Shared tables, separate schemas, separate databases, separate accounts. Each step costs more and lets a mistake reach
      fewer customers. Large or sensitive customers can get a stronger one.
checks:
  - q: What is a tenant?
    a: One customer of a shared application, such as a company, together with its users and data.
  - q: Why can row-level security do nothing even though it is switched on?
    a: Superusers and roles with BYPASSRLS skip it, and so does the table's owner unless it is forced.
boss:
  questions:
    - ideas: [one-filter-away, filter-by-default]
      q: >-
        All customers share the same tables, and developers add `WHERE tenant_id = ?` by hand. Explain the danger and describe
        something better.
      rubric:
        - One forgotten condition exposes every customer, and nothing fails visibly when it happens
        - Put the filter into the shared data layer so that it applies to every query by itself
        - Make reading across customers a separate, clearly named path that stands out
        - Test with two customers and expect nothing of the other's to appear
      followups:
        - Which kinds of query slip past a filter in the data layer?
    - ideas: [tenant-from-session]
      q: >-
        Some people work for several customers and switch between them. The page sends an `X-Tenant` header. How do you make that
        safe?
      rubric:
        - The header only says which customer they would like to use
        - The server checks on each request that this person is a member of that customer now
        - Their role is looked up for that customer, since it can differ from one to the next
        - Everything after that uses the checked value and never reads the header again
      followups:
        - Someone is removed from a customer while signed in. When do they lose access?
    - ideas: [database-as-second-lock]
      q: >-
        You suggest row-level security in PostgreSQL. A colleague switched it on, and tests still show other customers' rows. What
        might be wrong, and what is the trap with connection pools?
      rubric:
        - The application connects as the table owner, a superuser or a role that bypasses the rules
        - Some tables have no policy, or row security was never enabled for them
        - Pooled connections are reused, so a customer set for the whole session can leak into the next request
        - Set the customer for the transaction only, and fail when it is missing
      followups:
        - Is the filter in the application still needed once this works?
    - ideas: [beyond-the-tables]
      q: >-
        The database is perfectly separated. Name four other places where one customer's data could reach another, and how you would
        separate each.
      rubric:
        - Cache keys without the customer in them, solved by building it into every key
        - Files or links to files, solved by a prefix for each customer and short-lived links after a check
        - Search indexes and reports, solved by filtering inside the search and not afterwards
        - Background jobs, solved by carrying the customer with the job and setting it before work starts
      followups:
        - Which of these would your tests miss today?
    - move: spot
      ideas: [beyond-the-tables, tenant-from-session, filter-by-default]
      q: >-
        `scoped(clinic_id)` returns a database handle that only sees one clinic. Mark the lines where one clinic could still get
        another clinic's data.
      exhibit:
        title: reports/service.py
        language: python
        text: |
          def monthly_report(user, month):
              key = f"report:{month}"
              cached = cache.get(key)
              if cached:
                  return cached
              db = scoped(user.clinic_id)
              report = build(db.all("SELECT * FROM visits WHERE month = ?", month))
              cache.set(key, report, ttl=3600)
              return report

          def download(user, report_id):
              row = scoped(user.clinic_id).one("SELECT * FROM reports WHERE id = ?", report_id)
              return storage.signed_link(row.path, minutes=5)

          def queue_email(user, request):
              job = {"clinic": request.json["clinic"], "to": user.email}
              jobs.add("send_report", job)
      problems:
        - find: 'key = f"report:{month}"'
          why: >-
            The key names the month and not the clinic. The first clinic to ask fills the cache, and every other clinic gets
            its report for the next hour.
        - find: 'job = {"clinic": request.json["clinic"], "to": user.email}'
          why: >-
            The clinic comes from the request. A user can name another clinic, and the job will mail that clinic's report to
            them.
    - ideas: [how-far-apart, one-filter-away]
      q: >-
        A hospital wants to become a customer and demands its own database. Your product uses shared tables. What are the options, and
        what would you ask before you answer?
      rubric:
        - Lists steps from shared tables with stronger rules to an own schema, database or account
        - Weighs what each protects against with its cost in operation, updates and money
        - Asks what lies behind the demand, such as a law, an audit, or fear of a certain event
        - Considers offering stronger separation as a paid choice, built so that the code stays the same
      followups:
        - What would you be able to promise about backups?
---

## One building, many tenants

Most products that companies rent run once for everybody. One application, one database, hundreds of customers. Each customer is called a **tenant**. It is cheap and simple, and it rests on one promise: **you will never see each other.**

Breaking that promise is worse than most security problems. It hits all customers at once, and it is the one thing they will not forgive.

## One filter away

In shared tables, each row says whose it is:

```sql
SELECT * FROM visits WHERE clinic_id = 'c_17' AND month = '2026-11';
```

Take the first condition away and the query still works. It returns everyone's visits. There is no error, and in a test with one customer it even looks right. That is why this mistake survives for years.

## Who is asking?

Take the tenant from the **session**. If people can belong to several, the page may say which one they want to use now, and the server checks **on each request** that they belong to it and what their role is *there*. Someone can be an administrator at one clinic and a guest at another.

After that check, the rest of the code uses the checked value only.

## Three layers

**1. A data layer that filters by itself.** Handlers get a database handle that already knows the tenant. To look across tenants you must call something with an alarming name, such as `across_all_tenants()`, which is easy to find in a review.

**2. The database checks again.** PostgreSQL has **row-level security**:

```sql
ALTER TABLE visits ENABLE ROW LEVEL SECURITY;
ALTER TABLE visits FORCE ROW LEVEL SECURITY;
CREATE POLICY one_clinic ON visits
  USING (clinic_id = current_setting('app.clinic'));
```

Now a query without a filter gets only the rows of the current clinic. Three traps:

- Superusers and roles with `BYPASSRLS` **skip the rules**. Table owners do too, unless you `FORCE` them. Connect the application with a plain role.
- Connections are reused. Set the tenant with `SET LOCAL` inside the transaction, or the next request inherits it.
- If the tenant is not set, the query should **fail**, not return everything.

**3. Tests with two tenants.** Fill the database with clinic A and clinic B. Run through the application as A. Search every answer for anything that belongs to B.

## Beyond the tables

| Place | How it leaks | What to do |
|---|---|---|
| Cache | The key lacks the tenant | Build it into every key, in one helper |
| Files | Everyone's in one folder, with guessable names | A prefix per tenant, short-lived links after a check |
| Search | Results are filtered after the search | Filter inside the search |
| Jobs | The worker has no user, so no tenant | Carry it with the job, and set it first |
| Logs and errors | Another customer's data in a message | Do not log records |
| Support tools | Staff can see everybody | One customer, a limited time, a reason, a record |
| AI features | One index of documents for all | Filter by tenant before the model sees anything |

The cache deserves special care. A wrong cache key shows people each other's pages under normal use, with no attacker anywhere.

## How far apart?

| Separation | A mistake reaches | Cost |
|---|---|---|
| Shared tables | Everybody | Low |
| Own schema | Those reachable by the same role | Medium |
| Own database | One customer, if logins are separate too | High |
| Own cloud account | One customer | Highest |

You can mix. Small customers share, and a hospital gets its own database. Keep the application code the same for all, or you will be maintaining several products.

## Leaving

When a customer leaves, their data has to go from all those places as well: backups, search, files, logs. If you cannot say where a customer's data is, you cannot delete it either.

## In a review

1. Where does the tenant come from, and who checked it?
2. What happens if a developer forgets the filter?
3. Which role does the application use to connect, and do the rules apply to it?
4. Is the tenant in every cache key, file path and job?
5. Which test would fail if two customers could see each other?
