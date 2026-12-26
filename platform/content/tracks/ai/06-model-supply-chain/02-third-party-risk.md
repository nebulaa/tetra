---
title: Third-party model risk
level: intermediate
needs: [model-supply-chain.model-provenance]
summary: |
  Most teams consume models through someone else's API. That makes the provider part of your
  system. They receive your prompts and data, they can change model behaviour with an update,
  and their availability and security become yours. Managing it means reading the data terms,
  protecting API keys, pinning model versions, re-testing safety behaviour when anything
  changes, and deciding in advance what happens when the provider is unavailable.
sheets: [Secure_AI_Model_Ops_Cheat_Sheet.md]
resources:
  - {title: "LLM04 Supply Chain", url: "https://genai.owasp.org/llm2026/llm042026-supply-chain/", type: doc, source: OWASP}
  - {title: "AI Risk Management Framework", url: "https://www.nist.gov/itl/ai-risk-management-framework", type: doc, source: NIST}
  - {title: "Secure AI Framework", url: "https://saif.google/", type: doc, source: Google}
opener: >-
  You run a restaurant and have all your dishes cooked by another company. Guests never notice. What do you have
  to know about this company?
ideas:
  - id: part-of-your-system
    title: What a provider becomes
    idea: >-
      A part of your system that you do not control. Its outages, its changes and its leaks are yours as well.
  - id: read-the-terms
    title: What to ask about data
    idea: >-
      How long it is kept, whether it is used for training, who may look at it, and where it is processed. For
      exactly the product you use.
  - id: keys-are-money
    title: What a key is worth
    idea: >-
      Whoever has it spends your money and perhaps sees your data. Keep it on the server, one per use, with a
      spending limit.
  - id: models-change
    title: Why behaviour changes
    idea: >-
      Models are replaced and retired. Your prompts and protection were tested with the old one. Fix the
      version, and test before you switch.
  - id: plan-for-gone
    title: What if it fails
    idea: >-
      Decide beforehand what works without the model, and what you switch to. A second provider needs to be
      tested as well.
  - id: hidden-ai
    title: Where else it is
    idea: >-
      In tools you already use. A vendor adds an assistant, and your data goes to somebody whom nobody asked
      about.
checks:
  - q: Name three data questions to ask a model API provider.
    a: How long are prompts and outputs retained, are they used for training, and who at the provider can access them. Also where the data is processed.
  - q: Why pin a model version?
    a: So behaviour does not change without your knowledge. Prompts, guardrails and tests were validated against a specific version.
boss:
  questions:
    - ideas: [read-the-terms, part-of-your-system]
      q: What do you review before sending company data to a third-party model API?
      rubric:
        - Data retention and whether inputs are used for training
        - Where data is processed and stored, and applicable compliance commitments
        - Who can access the data at the provider, including for abuse monitoring
        - Whether the data being sent is permitted to leave by your own policies and contracts
      followups:
        - An employee uses a personal account on a consumer AI tool for work. What changes?
    - ideas: [keys-are-money]
      q: How should API keys for model providers be managed?
      rubric:
        - Stored in a secrets manager and never in client-side code or repositories
        - Calls made from the backend, not directly from browsers or mobile apps
        - Separate keys per environment and service, with spend limits and rotation
        - Monitoring for unusual usage that suggests a leaked key
      followups:
        - Why is a leaked model API key attractive to attackers?
    - ideas: [models-change]
      q: The provider releases a new model version and retires the old one. What is your process?
      rubric:
        - Maintain a regression suite covering quality, safety behaviour and injection resistance for your application
        - Run it against the new version before switching
        - Review prompts and guardrails that may behave differently
        - Roll out gradually with monitoring and the ability to revert while the old version remains
      followups:
        - What belongs in that suite that a generic benchmark would not cover?
    - ideas: [plan-for-gone, part-of-your-system]
      q: >-
        The provider has been down since nine o'clock. Your application answers customers' questions, sorts mail and checks photos with the model. What should happen in each case, and what must not happen?
      rubric:
        - Answers fall back to normal search or to people, and say so openly
        - Mail can wait in a queue
        - The photo check must not let everything through just because the check is missing
        - Limits repeated attempts, so that the return does not begin with a flood
        - Says that this has to be decided and tried out beforehand
      followups:
        - You have a second provider. What has to be tested before you may switch to it?
    - ideas: [hidden-ai, read-the-terms]
      q: >-
        The company that runs your customer database announces "new AI features, already switched on for you". What do you want to know, and what do you do today?
      rubric:
        - Which data goes to whom, and whether another company is behind it
        - Whether it is used for training, and how long it is kept
        - Whether it can be switched off, and switches it off until this is clear
        - Whether the contract allows it, and whether customers have to be told
        - Whether the assistant respects the rights that users have in the database
      followups:
        - How do you find out in future before it is switched on?
    - move: spot
      ideas: [keys-are-money, models-change, plan-for-gone]
      q: >-
        This is how a booking website sorts patients' messages with a model from outside. Mark what could cost money, or break without anybody noticing.
      exhibit:
        title: Message sorter, acme/bookings
        language: javascript
        text: |
          // runs in the browser
          const KEY = "sk-live-7f3a...";
          const MODEL = "big-model-latest";

          export async function sortMessage(text) {
            try {
              const response = await fetch("https://api.model.example/v1/answer", {
                method: "POST",
                headers: { Authorization: `Bearer ${KEY}` },
                body: JSON.stringify({
                  model: MODEL,
                  max_tokens: 20,
                  input: `Sort into emergency, booking or other: ${text.slice(0, 2000)}`,
                }),
                signal: AbortSignal.timeout(5000),
              });
              const { output } = await response.json();
              return ["emergency", "booking", "other"].includes(output) ? output : "other";
            } catch {
              return "other";
            }
          }
      problems:
        - find: 'const KEY = "sk-live-7f3a...";'
          why: >-
            Everybody who opens the page can read the key and use it at your expense. Calls belong on the server.
        - find: 'const MODEL = "big-model-latest";'
          why: >-
            The model behind this name changes without your doing. Fix a version, and test before you switch.
        - find: '} catch {'
          why: >-
            If the provider is down, every emergency quietly becomes "other". Sort to a person instead, and raise an alarm.
---
## Somebody else is cooking

You serve the dish, and another company cooks it. If it is late, guests wait at **your** table. If the recipe changes, **your** guests notice. If something is wrong with it, they come to **you**.

That is how it is with a model behind an interface. It is part of your system, and you cannot look into the kitchen.

## Four questions about data

1. **How long** is it kept?
2. Is it used for **training**?
3. **Who** may look at it, and when?
4. **Where** is it processed?

Read the page for exactly the product that you use. The same company often has other rules for private accounts, for certain models or for additional functions. And write down the date, since rules change.

## A key is cash

A key for a model is as good as money. Whoever has it can use the most expensive models at your expense, or sell access. Researchers calculated that a stolen cloud account can cause costs of more than **46,000 dollars a day** in this way.

- **Never in the browser** or in an app. Everybody can read it there. The call belongs on your server.
- **One for each use** and environment, so that you can block one without stopping everything.
- **A spending limit** at the provider, and an alarm well below it.
- In a **secret store**, and replaced as soon as somebody has seen it.

## The model changes

Models get old. Providers retire them, often with a **notice of two to six months**, and for previews of only a few weeks. Behind names such as "latest", they are replaced without your doing anything.

Everything you have tested, prompts, protection, format of the answers, was tested with **one** version. So:

- **Fix the version.**
- Have your **own set of tests**, with your tasks, your difficult cases and attempts to mislead it.
- Run it with the new version **before** you switch, then switch in small steps.
- Note the date on which the old one ends.

## When it is gone

A provider will be down at some point. Decide beforehand:

| Task | Without the model |
|---|---|
| Answering questions | Normal search, or a person |
| Sorting mail | Wait |
| **Checking something** | Stop, or have a person check. **Never** let everything through |

The last row is the dangerous one. A check that says "all right" when it cannot reach the model is an invitation.

A **second provider** helps if you have tested it. Your prompts will work differently there.

## The one nobody ordered

Your customer database, your mail program, the tool for meetings. They all get assistants, and often they are switched on at once. Then data goes to a company with which you have no contract.

Ask your vendors, put a line about it into the contracts, and look at the settings after each large update.

## In a review

1. Which models do we use, in which version, and who is responsible?
2. Where do the keys lie, and what is the most that one can cost?
3. What happens at each place if the provider does not answer?
4. When did we last test a change of model?
5. Which of our tools have an assistant that nobody has checked?
