---
title: Security vocabulary
level: beginner
summary: |
  Security has a small core vocabulary, and using it precisely is how you work with a team.
  Confidentiality, integrity and availability describe what a control protects. Least privilege
  limits what a compromised component can do. Defense in depth assumes any single control can
  fail. The OWASP Top 10 names the common classes of web weakness, and shared responsibility
  describes who secures what in the cloud.
sheets: [Security_Terminology_Cheat_Sheet.md, Authorization_Cheat_Sheet.md, Injection_Prevention_Cheat_Sheet.md]
resources:
  - {title: "OWASP Top 10", url: "https://top10.owasp.org/", type: doc, source: OWASP}
  - {title: "AWS shared responsibility model", url: "https://aws.amazon.com/compliance/shared-responsibility-model/", type: doc, source: AWS}
  - {title: "NIST glossary of security terms", url: "https://csrc.nist.gov/glossary", type: doc, source: NIST}
opener: >-
  A colleague says, "We found a vulnerability, it's serious, we need to be more secure." What would you ask them
  before doing anything?
ideas:
  - id: cia
    title: What exactly was harmed
    idea: >-
      Confidentiality means only the right people can read data. Integrity means it has not been wrongly
      changed. Availability means it can be used when needed. Naming the property says what is at stake.
  - id: who-versus-may
    title: Two questions that sound alike
    idea: >-
      Authentication establishes who the caller is. Authorization decides whether that caller may do this to
      this resource. A login without the second check lets any user reach another user's data.
  - id: least-privilege
    title: What an attacker inherits
    idea: >-
      A component should hold only the permissions its task needs. When it is compromised, the attacker gets
      exactly those, so the limit decides how far the damage spreads.
  - id: defense-in-depth
    title: Planning for a control to fail
    idea: >-
      Any single control can fail. Independent layers that address the same attack in different places mean one
      failure is contained and not a breach.
  - id: risk
    title: Which weakness to fix first
    idea: >-
      A vulnerability is a weakness, and a threat is something that could use it. Risk weighs how likely that is
      against how bad it would be, so a modest flaw on a login page can outrank a severe one nobody can reach.
checks:
  - q: Name the three CIA properties and one attack against each.
    a: >-
      Confidentiality, for example SQL injection that returns a user table. Integrity, for example a
      request altered in transit. Availability, for example a flood of requests that exhausts a server.
  - q: What does least privilege mean for a service that reads user records from a database?
    a: >-
      Its credential can read the tables it needs and nothing else. If the service is compromised,
      that limit is what the attacker inherits.
  - q: What is the difference between authentication and authorization?
    a: Authentication establishes who the caller is. Authorization decides what that caller is allowed to do.
boss:
  questions:
    - ideas: [cia]
      q: Explain the CIA triad and give a web application example of each property failing.
      rubric:
        - Confidentiality means only authorized parties can read the data, with a fitting example such as one user reading another's records
        - Integrity means data is not altered by unauthorized parties, with a fitting example such as a changed price in a checkout request
        - Availability means authorized parties can use the system when needed, with a fitting example such as a request flood
      followups:
        - Ransomware that encrypts files and also leaks them hits which properties?
    - ideas: [least-privilege, cia]
      q: >-
        A policy says Effect Allow, Action star, Resource star. What is wrong with it, what is at risk,
        and how would you fix it?
      rubric:
        - It allows every action on every resource, which violates least privilege
        - Both confidentiality and integrity are at risk, because the holder can read and change everything
        - The fix is to list the specific actions and the specific resources the principal needs
      followups:
        - How would you work out which actions the principal actually needs?
    - ideas: [who-versus-may]
      q: What is the difference between authentication and authorization, and what breaks when an application has only the first?
      rubric:
        - Authentication establishes identity
        - Authorization decides whether that identity may perform this action on this resource
        - With authentication only, any logged-in user can reach other users' data or admin functions, which is broken access control
      followups:
        - Where in a request's path should the authorization check live?
    - ideas: [risk, defense-in-depth]
      q: >-
        A scanner reports a critical flaw in an internal tool only two administrators can reach, and a medium flaw
        on the public login page. You can fix one this week. Which one, and what do you do about the other?
      rubric:
        - Risk combines how likely exploitation is with how bad the result would be, and the scanner's rating covers only part of that
        - The login page is exposed to everyone, so its flaw is far more likely to be used
        - Asks what each flaw would give an attacker before settling the order
        - The other flaw is not ignored; other layers such as restricted access and monitoring limit it until it is fixed
      followups:
        - What new fact would make you change the order?
---
## Confidentiality, integrity, availability

Every control protects one or more of three properties.

- **Confidentiality.** Only authorized parties can read the data.
- **Integrity.** The data has not been changed by an unauthorized party.
- **Availability.** Authorized parties can use the system when they need it.

Naming the property sharpens a finding. "SQL injection" becomes "SQL injection that lets an anonymous user read the customer table, a confidentiality failure". That sentence tells the reader what is at stake.

## Authentication and authorization

**Authentication** answers who the caller is. **Authorization** answers whether this caller may do this action on this resource. They fail differently. A system with strong login and no per-object checks lets any signed-in user read anyone's data, and that failure, broken access control, sits at the top of the OWASP Top 10.

## Least privilege and blast radius

A principal should hold the minimum permissions its task needs. A service that reads one table gets read access to that table. The reason is **blast radius**: when a component is compromised, the attacker inherits exactly what that component could do.

## Defense in depth

Assume any single control can fail. Input validation, parameterized queries, a least-privilege database user and monitoring all address SQL injection at different layers. If one fails, the others limit the damage.

## Vulnerability, threat, risk

- A **vulnerability** is a weakness.
- A **threat** is something that could exploit it.
- **Risk** combines how likely that is with how bad the outcome would be.

A severe vulnerability in a system nobody can reach may be lower risk than a modest one on your login page.

## Common weakness classes and their controls

| Class | Control |
|---|---|
| Broken access control | Check authorization on every request, per object |
| Injection | Parameterized queries, validated input |
| Cryptographic failures | TLS in transit, encryption at rest, managed keys |
| Security misconfiguration | Remove defaults, disable debug, harden headers |
| Vulnerable components | Patch, pin versions, scan dependencies |

## Shared responsibility

In the cloud, the provider secures the physical data centers, the hardware and the virtualization layer. You secure what you configure and put there: identities and permissions, network rules, data, and your application. Most cloud incidents are on the customer's side of that line.
