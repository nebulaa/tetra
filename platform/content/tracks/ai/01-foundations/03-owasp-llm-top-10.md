---
title: OWASP Top 10 for LLMs
level: beginner
needs: [foundations.how-llm-apps-work]
summary: |
  The OWASP Top 10 for LLM Applications is the common map of what goes wrong. The 2026 list is
  prompt injection, sensitive information disclosure, excessive agency, supply chain, data and
  model poisoning, unbounded consumption, misinformation, hidden context exposure, vector and
  embedding weaknesses, and improper output handling. It is a shared vocabulary and a checklist
  for reviews. This topic gives a few lines on each and points to where the track covers it in depth.
sheets: [LLM_Prompt_Injection_Prevention_Cheat_Sheet.md, AI_Agent_Security_Cheat_Sheet.md]
resources:
  - {title: "OWASP Top 10 for LLM Applications 2026", url: "https://genai.owasp.org/home/resources/owasp-genai-llm-top-10-2026/", type: doc, source: OWASP}
  - {title: "OWASP Top 10 for Agentic Applications", url: "https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications/", type: doc, source: OWASP}
  - {title: "MITRE ATLAS", url: "https://atlas.mitre.org/", type: doc, source: MITRE}
  - {title: "Web LLM attacks, with free labs", url: "https://portswigger.net/web-security/llm-attacks", type: lab, source: PortSwigger Web Security Academy}
  - {title: "Adversarial Machine Learning, a taxonomy and terminology (AI 100-2)", url: "https://csrc.nist.gov/pubs/ai/100/2/e2025/final", type: paper, source: NIST}
opener: >-
  A colleague has a list of ten common risks in AI applications and wants to work through them in order, fixing
  number one completely before starting number two. What do you think of that plan?
ideas:
  - id: map-not-ranking
    title: What the list is for
    idea: >-
      It gives everyone the same names and makes sure nothing obvious is skipped. Its order comes from votes and
      incidents across many systems, so it does not rank the risks in yours.
  - id: what-goes-in
    title: The risks that arrive with the input
    idea: >-
      Prompt injection, poisoned data and a compromised supply chain all change what the model does through
      something it was given. The controls are knowing your sources and keeping strangers' content apart.
  - id: what-it-can-reach
    title: The risks from what it can reach
    idea: >-
      Too much agency, leaked data, exposed hidden context and weak retrieval all come from access. They are
      fixed by ordinary access control and by granting less, whatever the model does.
  - id: what-comes-out
    title: The risks in what comes out
    idea: >-
      Unhandled output becomes script, queries or commands in the next system. Wrong output gets believed.
      Unlimited output runs up a bill. Validate it, have people check what matters, and set limits.
  - id: break-the-chain
    title: How small problems join up
    idea: >-
      Incidents usually chain several entries: injected text uses a tool that was not needed to read data and
      send it out. Injection cannot be fully prevented, so break one of the later links.
checks:
  - q: What is LLM01?
    a: Prompt injection. Input that changes the model's behaviour in ways the developer did not intend, directly from a user or indirectly through content the model processes.
  - q: What is excessive agency?
    a: An LLM system that has more functionality, permissions or autonomy than its task needs, so that a wrong or manipulated output leads to damaging actions.
  - q: Why should a system prompt never contain secrets?
    a: Because system prompts can be extracted. Anything in one should be treated as readable by users, and security must not depend on it staying hidden.
boss:
  questions:
    - ideas: [map-not-ranking]
      q: Name five entries from the OWASP Top 10 for LLM Applications and explain each in one sentence.
      rubric:
        - Names five genuine entries from the list
        - Gives an accurate one-sentence explanation of the first and second
        - Gives an accurate one-sentence explanation of the third and fourth
        - Gives an accurate one-sentence explanation of the fifth
      followups:
        - Which entry do you think is hardest to fix completely, and why?
    - ideas: [what-comes-out, break-the-chain]
      q: What is improper output handling, and how does it turn a prompt injection into a traditional vulnerability?
      rubric:
        - Model output is passed to another component without validation or encoding
        - Examples include rendering it as HTML, running it as SQL or shell, or using it in a request
        - An attacker who controls the output through injection then achieves XSS, SQL injection, SSRF or code execution
        - The control is to treat model output as untrusted input, with encoding, parameterization and sandboxing
      followups:
        - Why is this entry the one a web security engineer will find most familiar?
    - ideas: [what-comes-out]
      q: Explain unbounded consumption and how you would defend against it.
      rubric:
        - Uncontrolled use of the model that exhausts resources or money
        - Covers denial of service, cost attacks sometimes called denial of wallet, and model extraction through heavy querying
        - Defences include rate limits and quotas per user, limits on input size and output tokens, and timeouts and step limits for agents
        - Monitoring and budget alerts to detect abuse
      followups:
        - How could an attacker cause high cost with only a few requests?
    - ideas: [break-the-chain, what-it-can-reach]
      q: >-
        A web page tells a browsing assistant to open the user's private notes, and the assistant puts them into the address
        of an image it shows. Name the risks from the list that made this possible, and say which link you would break first.
      rubric:
        - Prompt injection, because the page's text was followed as an instruction
        - Excessive agency or sensitive information disclosure, because the assistant could read private notes while browsing
        - Improper output handling, because the image was loaded from an address the attacker chose
        - Breaks a link after the injection, such as the image loading or the access to notes, since injection cannot be fully prevented
      followups:
        - Which of those fixes would the users notice least?
    - ideas: [what-it-can-reach, map-not-ranking]
      q: >-
        During a review a user gets a chatbot to print its whole system prompt. The team wants to spend two weeks making the
        prompt impossible to extract. What do you advise?
      rubric:
        - The system prompt should be treated as something users can read
        - The question is what being able to read it gives an attacker, such as credentials or a rule enforced nowhere else
        - Move secrets out of the context and enforce the rules in code, after which the leak matters little
        - Hiding it better is at most a small extra and not worth two weeks
      followups:
        - Besides the system prompt, what else in the context might a user not be meant to see?
    - ideas: [what-goes-in, what-comes-out]
      q: >-
        A coding assistant suggests installing a package, and a developer installs it. The package did not exist until last
        week. Explain what may have happened, which risks from the list are involved, and how to prevent it.
      rubric:
        - Models sometimes invent plausible package names, which is the misinformation risk
        - An attacker registered a name that models tend to invent and put malicious code in it, which is a supply chain attack
        - Check that a package is real, established and wanted before installing it, since the suggestion is not evidence
        - Enforce it with something other than attention, such as an internal registry or an allow-list, or a rule against brand new packages
      followups:
        - Would a scanner for known vulnerabilities have caught this?
---
## Why a Top 10

It gives teams a shared vocabulary and reviewers a checklist. It is not a complete threat model, and the order is not a ranking for your system. Use it to make sure nothing obvious was skipped.

## The 2026 list

The current edition came out in August 2026.

**LLM01 Prompt Injection.** Input alters the model's behaviour against the developer's intent. *Direct* when the user types it. *Indirect* when it arrives inside content the model processes, such as a web page, a document or an image. Covered in the next module.

**LLM02 Sensitive Information Disclosure.** The system reveals personal data, credentials, proprietary information or other users' data, from training data, the context or connected systems. Covered in Data and RAG.

**LLM03 Excessive Agency.** The system has more tools, permissions or autonomy than it needs, so mistakes and manipulation have real consequences. Covered in Agents and tools.

**LLM04 Supply Chain.** Compromised or vulnerable models, datasets, adapters, libraries and tools. A model file can carry executable code, and a fine-tuned model can carry a backdoor. Covered in Model and supply chain.

**LLM05 Data and Model Poisoning.** Training, fine-tuning or retrieval data is manipulated to introduce biased, wrong or backdoored behaviour. Covered in Data and RAG.

**LLM06 Unbounded Consumption.** An attacker makes the system do work that costs far more than the request did, leading to outages, runaway bills or a copied model. Covered in Model and supply chain.

**LLM07 Misinformation.** The model produces false or fabricated content that people or systems act on, including invented package names that attackers then register.

**LLM08 Hidden Context Exposure.** The parts of the context the user was not meant to see come out: the system prompt, tool definitions, retrieved policy text, credentials. The real issue is depending on them staying hidden.

**LLM09 Vector and Embedding Weaknesses.** Problems in how RAG stores and retrieves: missing access control on retrieval, poisoned content in the index, one tenant's data reaching another, and recovery of source text from embeddings. Covered in Data and RAG.

**LLM10 Improper Output Handling.** Model output is used by another component without validation. This is where LLM problems become XSS, SQL injection, SSRF and remote code execution. Covered in Secure AI engineering.

## Coming from the 2025 list

You will still meet the 2025 numbers in reports and tools, so give the name along with the number.

| Entry | 2025 | 2026 |
|---|---|---|
| Excessive Agency | LLM06 | LLM03 |
| Supply Chain | LLM03 | LLM04 |
| Data and Model Poisoning | LLM04 | LLM05 |
| Unbounded Consumption | LLM10 | LLM06 |
| Misinformation | LLM09 | LLM07 |
| Hidden Context Exposure | LLM07, as System Prompt Leakage | LLM08 |
| Vector and Embedding Weaknesses | LLM08 | LLM09 |
| Improper Output Handling | LLM05 | LLM10 |

Nothing was dropped. Excessive Agency climbed three places as more applications were given tools. Improper Output Handling fell the furthest, and is no less harmful where it applies.

## Three groups

It helps to sort them by where the control lives.

| Group | Entries | Control lives in |
|---|---|---|
| What goes into the model | Prompt injection, poisoning, supply chain | Input sourcing, provenance, isolation |
| What the model can reach and do | Sensitive disclosure, hidden context exposure, vector weaknesses, excessive agency | Access control, least privilege, architecture |
| What happens to the output and the bill | Improper output handling, misinformation, unbounded consumption | Output validation, human review, limits |

## How the entries chain

Real incidents usually combine several.

```
Indirect prompt injection (LLM01)
   → the agent has a tool it did not need (LLM03)
   → it reads data the user should not see (LLM02 or LLM09)
   → the output is rendered as an image link that sends the data out (LLM10)
```

Breaking any link stops the chain. Since LLM01 cannot be fully prevented, the reliable breaks are at the other three.

## Using it in a review

For each entry ask two questions: can this happen here, and what limits the damage if it does? Record the answer even when it is "not applicable, because the application has no tools". The reasoning is what the next reviewer needs.

## Related frameworks

- **MITRE ATLAS** describes adversary tactics and techniques against AI systems with real case studies.
- **NIST AI 100-2** gives a taxonomy of attacks on machine learning: evasion, poisoning, privacy attacks and misuse.
- **The OWASP Top 10 for Agentic Applications** is a separate list for systems whose model plans and acts through tools. Read it beside this one when you review an agent.
