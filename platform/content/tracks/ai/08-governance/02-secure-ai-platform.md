---
title: Secure AI platform design
level: architect
needs: [agents-and-tools.sandboxing-and-oversight, secure-engineering.guardrails-evals-redteam]
summary: |
  When many teams build with LLMs, security scales through a platform. A central gateway sits
  between applications and model providers and applies authentication, logging, rate and spend
  limits, data controls and guardrails once for everyone. Around it sit approved models and
  tools, shared retrieval with access control, sandboxed execution, and evaluation tooling. The
  aim is a paved road where the secure way is also the fastest way to ship.
sheets: [Secure_AI_Model_Ops_Cheat_Sheet.md, AI_Agent_Security_Cheat_Sheet.md, Zero_Trust_Architecture_Cheat_Sheet.md]
resources:
  - {title: "Secure AI Framework", url: "https://saif.google/", type: doc, source: Google}
  - {title: "AI Risk Management Framework", url: "https://www.nist.gov/itl/ai-risk-management-framework", type: doc, source: NIST}
  - {title: "Secure AI Model Ops Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Secure_AI_Model_Ops_Cheat_Sheet.html", type: doc, source: OWASP}
opener: >-
  A city wants people to stop walking across the lawn. It can put up a sign, build a fence, or lay a path where
  people walk anyway. What does this teach you about AI in a large company?
ideas:
  - id: path-not-sign
    title: Why a platform works
    idea: >-
      People take the easiest way. If the safe way is the quickest, nobody needs to be forced.
  - id: one-entrance
    title: What a shared entrance gives you
    idea: >-
      Keys, limits, records and allowed models in one place, once for everybody.
  - id: it-is-a-target
    title: What it costs
    idea: >-
      One entrance can fail for everyone, and it sees everything. It has to be protected better than any single
      application.
  - id: user-goes-along
    title: Whose rights count
    idea: >-
      The person's identity travels to the search and to each tool. Otherwise the platform becomes a master key.
  - id: agents-have-names
    title: Who the agent is
    idea: >-
      An agent has an identity of its own, an owner and a task. When it works at night, it may do what it was
      given, and not what its owner may do.
  - id: grow-by-risk
    title: How to keep people on it
    idea: >-
      Few checks for harmless things, more for dangerous ones, and a way to try new things quickly.
checks:
  - q: What does an LLM gateway centralise?
    a: Provider credentials, authentication of calling applications, logging, rate and spend limits, model allow-lists, and guardrails.
  - q: Why does a platform improve security more than a policy document?
    a: Because controls are applied automatically for every team that uses it, instead of relying on each team to implement them correctly.
boss:
  questions:
    - ideas: [one-entrance, path-not-sign]
      q: Design the main components of an internal AI platform and say which risk each addresses.
      rubric:
        - A model gateway holding provider keys, with authentication, logging, quotas and model allow-lists, addressing key sprawl, cost and visibility
        - A retrieval service that enforces document permissions, addressing data leakage
        - A tool layer with per-user authorization and an approved registry, addressing excessive agency and tool supply chain
        - Sandboxed execution, guardrails and evaluation tooling, addressing code execution risk and regression
      followups:
        - Which component would you build first if you had one quarter?
    - ideas: [it-is-a-target]
      q: What are the trade-offs of forcing all LLM traffic through a central gateway?
      rubric:
        - Benefits include consistent controls, one place for credentials, visibility and cost control
        - Costs include a single point of failure and added latency
        - It can lag behind new provider features and frustrate teams
        - It concentrates sensitive data, so the gateway and its logs need strong protection
      followups:
        - How do you stop teams bypassing it with their own keys?
    - ideas: [user-goes-along, agents-have-names]
      q: How do you handle identity through an AI platform so that actions are attributable and authorized?
      rubric:
        - Authenticate both the calling application and the end user
        - Propagate the end user's identity to retrieval and tools so authorization uses their permissions
        - Give agents their own identities with scoped, short-lived credentials
        - Record the user, the agent and the action together in audit logs
      followups:
        - An agent acts overnight with no user present. Whose authority does it act under?
    - ideas: [grow-by-risk, path-not-sign]
      q: >-
        Six months after the start, a third of the teams still go round your platform with their own keys. What do you do first, and what only at the end?
      rubric:
        - Asks them why, and takes the reasons seriously, such as missing models, waiting times or missing functions
        - Removes the most frequent reason
        - Makes the shared way cheaper or easier, for example with ready-made records and limits
        - Finds the private keys through bills and network records
        - Blocks the other ways only when the good one works, with a date and exceptions
      followups:
        - One team has a really good reason. How do you deal with it?
    - ideas: [one-entrance, it-is-a-target]
      q: >-
        You are building the shared entrance to the models. Decide what it does itself and what it leaves to the applications, and explain it with three examples.
      rubric:
        - At the entrance is what is the same for all, such as keys, limits, allowed models and basic records
        - In the application is what needs knowledge of the task, such as rights to a booking or the encoding of output
        - A general filter at the entrance does not know the purpose and blocks wrongly
        - Says clearly to teams what they still have to do themselves
        - Decides what happens if the entrance fails
      followups:
        - A team relies on "the platform does security". What could happen?
    - move: spot
      ideas: [user-goes-along, agents-have-names, it-is-a-target, one-entrance]
      q: >-
        This is the design of a company's AI platform. Mark what turns it into a master key or a single weak point.
      exhibit:
        title: Design of the AI platform, version 3
        language: yaml
        text: |
          entrance:
            sign_in: each application with its own identity
            models: approved list, fixed versions
            limits: per application and per person
            if_down: applications fall back to search or people
          records:
            content: full text of all applications in one place
            readers: all developers, for debugging
          document_search:
            sources: wiki, contracts, HR
            rights: checked for the application
          tools:
            register: checked before they are added
            called_with: rights of the signed-in person
          agents:
            identity: shared account "ai-agents"
            at_night: rights of the person who created them
            stop: per agent, within a minute
      problems:
        - find: 'readers: all developers, for debugging'
          why: >-
            All the company's conversations with AI, open to every developer. Separate them by application, with few readers and short times.
        - find: 'rights: checked for the application'
          why: >-
            If the application may read contracts, everybody who uses it can. The person's rights have to count in the search.
        - find: 'identity: shared account "ai-agents"'
          why: >-
            Afterwards, nobody can say which agent did it, and each one can do what all of them can. Give each its own identity.
        - find: 'at_night: rights of the person who created them'
          why: >-
            The agent can do everything that person can, while nobody is watching. Give it only what its task needs.
---
## The path across the lawn

There is a sign on the lawn, "Please keep off". Next to it is a trodden path. People walk where it is shortest.

You can build a fence. Then they climb over it. Or you lay a proper **path** where they walk anyway.

Twelve teams are building something with AI. Each has its own key, its own rules and no records. A document with 40 pages of rules is the sign. A **platform** is the path.

## What belongs to it

```
applications ─▶ ENTRANCE ─▶ models
                   │
     ┌─────────────┼──────────────┐
 document search  tools      closed rooms
 with rights      register   for code
```

| Part | Prevents |
|---|---|
| **Entrance** to the models | Keys everywhere, surprising bills, unknown models |
| **Document search** with rights | Answers from documents that somebody may not read |
| **Register of tools** | Unknown servers, and rights that are too wide |
| **Closed rooms** | Code running where it should not |
| **Test tools** | Each team starting from zero |

Begin with the entrance. It gives you at once what you lack most, a **list** of who is using what.

## What it does not do

The entrance does not know what an application is **for**. It cannot know whether this patient may see this booking, or whether an answer will be shown in a browser.

Write down what stays with the teams. "The platform takes care of security" is the most dangerous sentence in the house.

## Everything through one door

A shared entrance has its price:

- If it is **down**, everything is down. So each application needs a plan for this.
- It sees **everything**. Its records are the most interesting ones in the company. Keep them separate, short and with few readers.
- It is always **behind**. The new model came out yesterday, and you have it in three weeks. Then people walk across the lawn again.

## Whose rights?

There are two identities in each request, the **application** and the **person**. Both have to travel along to the last tool. If only the application is checked, everybody who may use it can do what it can.

And **agents**? They have a name of their own, an owner and a task. If one works at night, nobody is signed in. Then it should be able to do what **its task** needs. Not what the person can who set it up.

In the records, it says "agent *invoice check*, on behalf of Ana, called *read invoice*".

## How to keep the lawn green

- **By risk.** An assistant for internal texts goes live after an afternoon. One that moves money goes through a real review.
- **A place to try things**, with invented data and a small budget, open to everybody at once.
- **Something for them.** Records, limits and test tools without any work of their own.
- **Ask those who leave.** They know what is missing.
- And only then the **fence**. No more private keys, from a certain date on.

## In a review

1. How many applications go through the entrance, and how many do not?
2. How long does it take from the idea to the first attempt?
3. Do the person's rights reach the last tool?
4. What happens in each application when the entrance is down?
5. Who can read all the records?
