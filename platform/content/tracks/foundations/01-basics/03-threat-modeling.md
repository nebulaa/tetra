---
title: Threat modeling
level: beginner
summary: |
  Threat modeling asks, before you build or review something, who can do what to which data
  across which boundary, and what happens if they succeed. You name the assets, draw the trust
  boundaries, list the data flows that cross them, and ask a fixed set of questions about each
  flow. STRIDE is the most common set. The output is a list of threats and the controls that
  address them, not a list of exploits.
sheets: [Threat_Modeling_Cheat_Sheet.md, Abuse_Case_Cheat_Sheet.md, Attack_Surface_Analysis_Cheat_Sheet.md]
resources:
  - {title: "Threat Modeling Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html", type: doc, source: OWASP}
  - {title: "Threat Modeling Manifesto", url: "https://www.threatmodelingmanifesto.org/", type: doc, source: threatmodelingmanifesto.org}
  - {title: "STRIDE threat categories", url: "https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats", type: doc, source: Microsoft}
  - {title: "OWASP Threat Dragon, a free diagramming tool", url: "https://owasp.org/projects/threat-dragon", type: tool, source: OWASP}
opener: >-
  Your team is about to add a feature that lets users upload a profile photo. Before anyone writes code, what
  could go wrong?
ideas:
  - id: start-with-assets
    title: What to name before looking for threats
    idea: >-
      Start with what you are building and what is worth protecting: data, credentials, the ability to keep
      running. A threat only matters because of what it reaches.
  - id: trust-boundary
    title: The line where you stop believing
    idea: >-
      A trust boundary is where the level of trust changes. You do not control what arrives from the other side,
      so it must be authenticated, authorized or validated before use.
  - id: follow-the-flows
    title: Where to spend your questions
    idea: >-
      Draw the components and the data moving between them. The flows that cross a trust boundary are the ones
      to question, including those inside a system people call internal.
  - id: stride
    title: A set of questions so nothing is forgotten
    idea: >-
      For each crossing flow ask about spoofing, tampering, repudiation, information disclosure, denial of
      service and elevation of privilege. They are prompts for thinking, not a list of exploits.
  - id: decide
    title: What happens to a threat you found
    idea: >-
      Each threat is mitigated, removed with the feature, handed to someone better placed, or knowingly accepted
      by someone with the authority. Ignoring it is not accepting it.
  - id: useful-output
    title: When a threat model has done its job
    idea: >-
      It is short, matches a diagram the team recognises, and leads to work that gets done. A thorough one that
      nobody acts on has failed.
checks:
  - q: What is a trust boundary?
    a: >-
      The line between two components where the level of trust changes. Anything crossing it should be
      validated, because you cannot assume the sender is who it claims to be or that the data is unaltered.
  - q: What does STRIDE stand for?
    a: Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege.
  - q: What are the four questions of the Threat Modeling Manifesto?
    a: What are we working on? What can go wrong? What are we going to do about it? Did we do a good enough job?
boss:
  questions:
    - ideas: [trust-boundary, follow-the-flows]
      q: >-
        What is a trust boundary, and why does a data flow that crosses one need different treatment
        from one that stays inside a single component?
      rubric:
        - A trust boundary is where the level of trust changes between components
        - Inside a component you control the code and the data, across a boundary you do not control what the sender sends
        - Data crossing a boundary must be authenticated, authorized or validated before it is used
      followups:
        - Give an example of a boundary that people forget, inside a system that is entirely "internal".
    - ideas: [stride, start-with-assets]
      q: Take a login request from a browser to an API. Apply three STRIDE categories to it.
      rubric:
        - Correctly applies a first category, for example spoofing of the user's identity through stolen or guessed credentials
        - Correctly applies a second category, for example tampering with or disclosure of the credentials in transit without TLS
        - Correctly applies a third category, for example denial of service by flooding login, or elevation of privilege if the check can be skipped
        - Names at least one control that matches a threat it raised
      followups:
        - Which of your three would you fix first, and how did you decide?
    - ideas: [trust-boundary, follow-the-flows]
      q: >-
        Given the line "user_input, then validate(), then db.query()", identify the source, the boundary
        and the sink, and say what goes wrong if the middle step is skipped.
      rubric:
        - The source is user_input, which is untrusted
        - validate() is where untrusted data becomes trusted, so it is the boundary
        - db.query() is the sink where the data is used
        - If validation is bypassed the sink receives untrusted data, which enables injection
      followups:
        - Is validation alone the right control for a database query?
    - ideas: [decide, useful-output]
      q: >-
        A threat model for a payment page lists thirty threats. Three months later nothing has changed, and the
        team says the risks were accepted. What went wrong, and what would you do differently?
      rubric:
        - Accepting a risk needs a named person with the authority, who knows what they are accepting; silence is not acceptance
        - Thirty unranked threats give nobody a place to start, so rank them by likelihood and harm
        - Each threat needs a decision, which is to mitigate, eliminate, transfer or accept
        - Threats to be mitigated become work items with an owner, and someone checks they were done
      followups:
        - Which of the four questions did this team skip?
---
## The four questions

The Threat Modeling Manifesto reduces the practice to four questions:

1. What are we working on?
2. What can go wrong?
3. What are we going to do about it?
4. Did we do a good enough job?

Everything else is technique for answering them.

## Assets, boundaries, flows

- An **asset** is what you are protecting: user data, a token, a secret, the availability of a service.
- A **trust boundary** is a line where the level of trust changes: between the internet and your load balancer, between your API and your database, between your service and a third-party API.
- A **data flow** is a value that crosses a boundary: a login request, an API call carrying a token, a file a service reads.

Draw the components as boxes, the flows as arrows, and the boundaries as dashed lines. If an arrow crosses a dashed line, it gets questions.

## STRIDE as questions

For each flow that crosses a boundary:

- **Spoofing.** Can someone pretend to be the sender?
- **Tampering.** Can someone change the value in transit or at rest?
- **Repudiation.** Can an actor deny having done it, because nothing recorded it?
- **Information disclosure.** Can someone read the value who should not?
- **Denial of service.** Can someone stop the flow?
- **Elevation of privilege.** Can the flow let a less-trusted actor act as a more-trusted one?

You are not looking for exploits. You are asking the questions and writing down the ones without a good answer.

## Worked example

`Browser → (HTTPS) → API → (TCP) → Database`

| Flow | Question | Finding | Control |
|---|---|---|---|
| Browser → API | Spoofing | Anyone can call the API | Authenticate every request |
| Browser → API | Elevation of privilege | User A requests user B's record by id | Authorize per object, not only per endpoint |
| API → Database | Tampering | User input is concatenated into SQL | Parameterized queries |
| API → Database | Information disclosure | API's database user can read every table | Least privilege on the database credential |
| All | Repudiation | No record of who read which record | Audit logging without credentials in it |

## Deciding what to do

Each finding gets one of four answers: mitigate it with a control, eliminate it by removing the feature or the flow, transfer it to someone better placed to handle it, or accept it explicitly. Accepting a risk is a legitimate answer when someone with the authority to accept it does so knowingly. Ignoring it is not the same thing.

## What good looks like

A useful threat model is short, tied to a diagram the team recognises, and produces work items. A threat model nobody acts on has not done its job, however thorough it is.
