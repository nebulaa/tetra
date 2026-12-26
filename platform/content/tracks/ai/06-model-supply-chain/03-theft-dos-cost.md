---
title: Theft, DoS and cost abuse
level: intermediate
needs: [attacks-on-models.extraction-and-membership]
summary: |
  A deployed model is an expensive resource exposed through an API. Attackers can drain it
  through very long or very numerous requests, which hurts availability and the bill. They can
  query it systematically to copy its behaviour into their own model, or steal the weights
  outright if storage is poorly protected. Controls are rate limits and quotas per user, caps
  on input and output size, step and time limits for agents, budget alerts, and ordinary access
  control on weights.
sheets: [Denial_of_Service_Cheat_Sheet.md]
resources:
  - {title: "LLM06 Unbounded Consumption", url: "https://genai.owasp.org/llm2026/llm062026-unbounded-consumption/", type: doc, source: OWASP}
  - {title: "Denial of Service Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Denial_of_Service_Cheat_Sheet.html", type: doc, source: OWASP}
  - {title: "MITRE ATLAS", url: "https://atlas.mitre.org/", type: doc, source: MITRE}
opener: >-
  A pizzeria offers free delivery. Somebody orders a hundred pizzas to a wrong address. What does that have in
  common with an AI chat on a public website?
ideas:
  - id: cost-is-uneven
    title: Why it is so easy
    idea: >-
      A short question is cheap for the attacker and can cause a lot of work for you. This uneven price is the
      weak point.
  - id: wallet-not-uptime
    title: What denial of wallet is
    idea: >-
      The service keeps running, and grows to meet the demand. What breaks is the bill.
  - id: count-tokens
    title: What to limit
    idea: >-
      Not only requests. Count tokens or money, by user and in total. One request can cost as much as a
      thousand.
  - id: loops-multiply
    title: What makes it worse with agents
    idea: >-
      Each step causes further ones. Limit steps, depth, time and money for the whole task.
  - id: hard-stop
    title: What a real limit is
    idea: >-
      One that stops. An alarm only informs you, and at three in the morning, nobody reads it.
  - id: three-ways-to-steal
    title: How a model gets stolen
    idea: >-
      As a file from storage, by copying it with questions, or by using your key. Each needs a different
      protection.
checks:
  - q: What is a denial of wallet attack?
    a: Deliberately driving up usage of a pay-per-use service so that the victim faces a large bill, even if the service stays available.
  - q: What is model extraction?
    a: Querying a model many times and training another model on the responses to replicate its behaviour without access to the weights.
boss:
  questions:
    - ideas: [cost-is-uneven, loops-multiply]
      q: How can an attacker cause disproportionate cost or load on an LLM application?
      rubric:
        - Sending very long inputs or requests that produce very long outputs
        - High request volume, including from many accounts
        - Triggering agent loops or tool chains that multiply model calls
        - Exploiting features with expensive processing, such as large document or image inputs
      followups:
        - Which of these could a single request achieve?
    - ideas: [count-tokens, hard-stop]
      q: What limits would you put on a public-facing LLM feature?
      rubric:
        - Authentication and per-user rate limits and quotas
        - Maximum input size and maximum output tokens
        - Step, time and spend limits for agent runs
        - Budget alerts and automatic cut-offs, with monitoring for anomalous usage
      followups:
        - How do you set limits without hurting legitimate heavy users?
    - ideas: [three-ways-to-steal]
      q: How would you protect a proprietary fine-tuned model from theft?
      rubric:
        - Access control and encryption on stored weights, with tight control of who and what can read them
        - Monitoring and limiting query patterns that suggest systematic extraction
        - Avoid exposing unnecessary detail such as full probability outputs
        - Legal and contractual terms as a supporting control
      followups:
        - Can extraction be fully prevented for a model anyone can query?
    - ideas: [wallet-not-uptime, hard-stop]
      q: >-
        On Monday, there is a bill for 38,000 dollars for a small AI feature. The monitoring was green all weekend. What happened, how do you find out, and what do you change?
      rubric:
        - The service was available, so monitoring for outages had nothing to report
        - Looks at usage by key, user, time and size to find the source
        - Considers a stolen key, a loop in their own program, and deliberate abuse
        - Blocks the source and replaces the key, and speaks to the provider
        - Sets a limit that stops, with an alarm well before it
      followups:
        - What if the reason was a real success and thousands of new customers?
    - ideas: [hard-stop, count-tokens]
      q: >-
        You are to set a daily limit for a chat for patients. If it is too low, it annoys patients. If it is too high, it does not protect. How do you find the number, and what happens when it is reached?
      rubric:
        - Looks at what ordinary patients use, and sets it well above that
        - Several levels, by request, by patient and in total
        - Patients who are signed in get more than strangers
        - At the limit, something simpler takes over, with a friendly explanation
        - One person who uses up their share must not block all others
      followups:
        - Somebody makes a thousand accounts. Which level catches this?
    - move: spot
      ideas: [count-tokens, loops-multiply, hard-stop, cost-is-uneven]
      q: >-
        These are the limits of a public assistant that finds a clinic and uses an agent. Mark what still lets one visitor run up a huge bill.
      exhibit:
        title: Limits of the clinic finder
        language: yaml
        text: |
          access:
            sign_in: not needed
            captcha: after 20 requests
          per_visitor:
            recognized_by: cookie
            requests: 60 per hour
          per_request:
            input: up to 200,000 tokens
            output: up to 2,000 tokens
            time: 60 seconds for each step
          agent:
            steps: until the task is finished
            tools: [search, maps]
            started_helpers: at most 2, without helpers of their own
          total:
            budget: 100 USD a day
            when_reached: mail to the team
      problems:
        - find: 'recognized_by: cookie'
          why: >-
            Whoever deletes the cookie is a new visitor. For expensive features, ask people to sign in, and limit by address as well.
        - find: 'input: up to 200,000 tokens'
          why: >-
            Such a question has a few hundred words at most. Sixty requests of this size each hour are expensive without breaking any limit.
        - find: 'steps: until the task is finished'
          why: >-
            An agent that goes round in circles is never finished. Limit steps, total time and money for each task.
        - find: 'when_reached: mail to the team'
          why: >-
            Nothing stops. The bill keeps growing until somebody reads their mail. Switch to a simpler answer or stop.
---
## A hundred pizzas

Ordering costs nothing, baking does. Whoever has something against the pizzeria needs only a telephone.

With models, it is similar. Writing a question takes a second. **Answering** it needs expensive machines. This uneven price is what the attack uses.

OWASP calls it **unbounded consumption**.

## Full or broke

With an ordinary attack, a service gets so much to do that it **collapses**. In the cloud, it often does not. It grows, takes more machines, asks the model more often, and everything stays green.

What breaks is the **bill**. This is called denial of wallet. Your monitoring does not notice, since it looks for outages.

## What is expensive

- **Long inputs**, for example a whole book with "summarize this"
- **Long outputs**, "write a thousand variations"
- **Many requests**, spread over many accounts
- **Agents.** Each step carries everything so far along and causes further steps. An agent that goes round in circles can cost more in one night than all your users in a month.

A limit of "60 requests an hour" does not catch the first two. So count **tokens or money**.

## Limits that hold

| Level | Example |
|---|---|
| Per request | Largest input, largest output |
| Per task | Steps, depth, time, money |
| Per person | Amount per day |
| Everything | Amount per day for the whole feature |

A limit is one only if it **stops**. A mail at three in the morning is a letter to somebody who is asleep. You need the alarm as well, at half the amount, so that you can look before it stops.

What happens then? Not an error message, but something simpler. A list of frequent questions, a smaller model, or "come back tomorrow".

Set the limit for the provider's key **at the provider**, too. If the key is stolen, your own limits are bypassed.

## Not every wave is an attack

It may be a mistake in your own program that repeats a failed request forever. Or a newspaper has written about you. Good limits help in all three cases, and good records tell you which one it was.

## Three ways to a stolen model

1. **The file.** Somebody copies the weights from storage. Few rights, records, an alarm at large transfers.
2. **The questions.** Somebody asks until they have a copy. Known users, limits, less detail. See the topic on extraction.
3. **The access.** Somebody uses your key or your servers and pays nothing. Keys on the server, a spending limit, replacing them quickly.

If you use somebody else's model, only the third concerns you. It is also the most common, as far as one can tell.

## In a review

1. What is the most expensive single request that we accept?
2. What is the most that one person can cost us in a day, and all together?
3. What happens when a limit is reached, and does it really stop?
4. Can an agent go round in circles, and for how long?
5. Who notices at the weekend?
