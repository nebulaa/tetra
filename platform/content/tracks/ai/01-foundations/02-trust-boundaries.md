---
title: Threat modeling LLM apps
level: intermediate
needs: [foundations.how-llm-apps-work]
summary: |
  Threat modeling an LLM application starts with the same questions as any system and adds one
  rule. The model sits on the untrusted side of every boundary, because its output is shaped by
  whatever text reached its context. So you map every source of text going in, every action
  taken on what comes out, and what the application's identity can reach. The most dangerous
  designs combine access to private data, exposure to untrusted content and a way to send data out.
sheets: [Threat_Modeling_Cheat_Sheet.md, AI_Agent_Security_Cheat_Sheet.md]
resources:
  - {title: "MITRE ATLAS, adversarial threat landscape for AI systems", url: "https://atlas.mitre.org/", type: doc, source: MITRE}
  - {title: "The lethal trifecta for AI agents", url: "https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/", type: doc, source: Simon Willison}
  - {title: "Secure AI Framework", url: "https://saif.google/", type: doc, source: Google}
  - {title: "AI Agent Security Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html", type: doc, source: OWASP}
  - {title: "Threat Modeling Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html", type: doc, source: OWASP}
opener: >-
  A team wants an assistant that reads your email, looks things up on the web and can send messages for you.
  Each of those sounds useful alone. What worries you about having all three together?
ideas:
  - id: model-outside
    title: Which side of the line the model is on
    idea: >-
      Put the model on the untrusted side. Its output depends on every text it read, so if a stranger can
      influence any of that text they can influence the output.
  - id: find-the-inputs
    title: The ways in that teams forget
    idea: >-
      The user's message is the obvious one. Documents, web pages, emails, file names, tool results, tool
      descriptions and saved memory are ways in as well, even for someone who can never open the application.
  - id: three-together
    title: The combination that leaks data
    idea: >-
      Private data, content from strangers, and a way to send things out. The content gives the orders, the data
      is what they ask for, and the way out carries it off. Remove any one and that theft fails.
  - id: hidden-ways-out
    title: Ways out that nobody listed
    idea: >-
      An image address, a link preview, a web request, a public share link or a comment on a shared document can
      all carry data out. A system without a send button can still leak.
  - id: whose-permissions
    title: Whose permissions the tools use
    idea: >-
      With a powerful service account, anyone who can steer the model can use that account. With the user's own
      permissions, checked in the tool on every call, a steered model can do no more than that user could.
checks:
  - q: Why is the model treated as untrusted in a threat model?
    a: >-
      Its output depends on every piece of text in its context. If any of that text can be influenced
      by an attacker, so can the output, and the model cannot be relied on to resist.
  - q: What three capabilities are dangerous in combination?
    a: >-
      Access to private data, exposure to untrusted content, and the ability to communicate externally.
      Together they let injected instructions read secrets and send them out.
  - q: Where should authorization for a tool call be enforced?
    a: In the application code that executes the tool, using the end user's identity and permissions, not in the prompt.
boss:
  questions:
    - ideas: [find-the-inputs, model-outside]
      q: When you threat model an LLM application, what do you add to a normal data flow diagram?
      rubric:
        - Every source of text that reaches the context, including documents, tool results and memory
        - Every place model output is used, including rendering, tool calls, code execution and stored memory
        - The identity and permissions the application uses when it acts on the model's behalf
        - The model itself marked as untrusted, with boundaries drawn around it
      followups:
        - Which of those is most often missing from a team's first diagram?
    - ideas: [three-together, hidden-ways-out]
      q: Explain the combination of capabilities that makes data theft through an AI agent possible, and what removing each one does.
      rubric:
        - Access to private data, exposure to untrusted content, and a channel to send data externally
        - Untrusted content carries instructions, private data is the target, and the external channel is how it leaves
        - Removing any one breaks the attack chain
        - Recognises exfiltration channels are not only obvious ones, for example rendered image URLs or links
      followups:
        - Give an example of an external communication channel a team might not realise they had.
    - ideas: [whose-permissions]
      q: An LLM app calls internal APIs using a service account with broad access. Why is that a problem, and what is the alternative?
      rubric:
        - The model becomes a confused deputy, able to act with the service account's privileges for any user
        - A user or injected content can ask for data or actions the user is not entitled to
        - The alternative is to act with the end user's identity and permissions for each call
        - Authorization is checked in the tool or API, not left to the model's judgement
      followups:
        - What makes passing the user's identity through hard in practice?
    - ideas: [three-together, hidden-ways-out]
      q: >-
        A product manager says their research agent is safe because it can only read: it fetches web pages and searches the
        company wiki, and it has no tool that sends anything. Is it safe?
      rubric:
        - It has private data in the wiki and content from strangers in the web pages
        - Fetching a web page is itself a way out, because the address requested can contain data
        - A page could tell the agent to search the wiki and then fetch an address that includes what it found
        - Break the combination, such as fetching only from an allow-list or keeping browsing and wiki access in separate agents
      followups:
        - The team suggests blocking addresses with a query string. Is that enough?
    - ideas: [find-the-inputs, model-outside]
      q: >-
        A coding assistant reads the issue a developer is assigned, edits the code and opens a pull request. List who can
        put text in front of it, and say what you would limit first.
      rubric:
        - Anyone who can open or comment on an issue, which on a public project is everyone
        - Text already in the repository counts too, such as comments, documentation and dependency files
        - The output of tools it runs, such as test logs or package pages, is another way in
        - Limits what it can reach first, such as no secrets in its environment, restricted network access, and a person reviewing before merge
      followups:
        - Why is a review of the pull request not enough on its own?
    - ideas: [whose-permissions, model-outside]
      q: >-
        An HR assistant answers questions about payroll. To save time it reads the payroll system with an administrator
        account, and the system prompt tells it to discuss only the asking employee's own salary. What do you tell the team?
      rubric:
        - The only thing protecting other people's salaries is an instruction the model may not follow
        - Anyone who can steer the model can read whatever the administrator account can read
        - Look up payroll as the asking employee, or have the tool take the employee from the session and never from the model
        - Then even a fully steered model has no other salary to reveal
      followups:
        - Managers may see their team's salaries. Where does that rule go?
---
## Start from the usual questions

What are we building, what can go wrong, what will we do about it, and did we do enough. The assets, boundaries and data flows of Foundations still apply. Three things are new.

## 1. The model is on the untrusted side

Draw a boundary around the model. Text goes in from several sources and text comes out. Because the output is a function of *all* the input, if any input is attacker-influenced then so is the output.

```
              ┌──────────── untrusted ────────────┐
user input ──▶│                                   │──▶ shown to user
documents  ──▶│              MODEL                │──▶ tool call + arguments
tool results ▶│                                   │──▶ written to memory
memory     ──▶│                                   │──▶ code to execute
              └───────────────────────────────────┘
```

Every arrow on the right is a place where untrusted output meets something that matters. Each needs a control *in your code*.

## 2. Inventory the inputs

List everything that can put text into the context. Teams always remember the user's message. They forget:

- Retrieved documents, and who can write to the document store.
- Web pages the agent fetches.
- Emails, tickets, calendar invitations, chat messages, pull request descriptions.
- File names, metadata, code comments.
- Tool descriptions from third-party tool servers.
- Results returned by any tool.
- Long-term memory written in an earlier session.

If an attacker can cause text to appear in any of these, they have an input channel, even if they can never talk to your application.

## 3. Inventory the outputs and what they can do

| Output goes to | Risk | Control |
|---|---|---|
| A browser as HTML or markdown | Script injection, data exfiltration through image or link URLs | Encode output, restrict what can render, content security policy |
| A tool call | Action the user should not be able to take | Authorize in the tool with the user's identity |
| A shell, SQL engine or interpreter | Injection | Sandbox, parameterize, allow-list |
| Another model or agent | Injection carried downstream | Treat as untrusted input there too |
| Memory | Persistent manipulation | Validate and attribute what is stored |

## The dangerous combination

An agent is at serious risk of leaking data when it has all three of:

1. **Access to private data.**
2. **Exposure to untrusted content.**
3. **A way to communicate externally.**

Untrusted content delivers the instructions, private data is what they ask for, and the external channel carries it out. Remove any one and that attack fails. This is the most useful single test to apply to an agent design.

External channels are easy to miss. Sending an email is obvious. Rendering a markdown image whose URL contains data, making a web request, creating a public link, or writing to a shared document are all channels too.

## Whose authority?

When the application calls an API because the model asked, whose permissions does the call use?

- If it uses a powerful **service account**, the model is a confused deputy. Anyone who can influence it can use that account's access.
- If it uses the **end user's** identity, the worst a manipulated model can do is what that user could already do.

Prefer the second. Check authorization in the tool, on every call, as you would for any API endpoint.

## STRIDE for an LLM app

- **Spoofing.** Injected text impersonates the system or the user.
- **Tampering.** Poisoned documents, memory or training data.
- **Repudiation.** No record of which input led to which action.
- **Information disclosure.** System prompt leakage, training data leakage, other users' data returned by retrieval.
- **Denial of service.** Unbounded token use, runaway agent loops, cost attacks.
- **Elevation of privilege.** The model's tools are used with more authority than the requesting user has.

MITRE ATLAS catalogues real techniques against AI systems in the same style as ATT&CK, and is a good source of "what can go wrong".

## A worked example

A support bot answers from help articles (RAG) and can look up an order by number.

| Question | Finding | Control |
|---|---|---|
| Who can write help articles? | A compromised CMS account could plant instructions | Review and restrict write access; treat articles as untrusted |
| Whose orders can it look up? | The tool accepts any order number | Tool checks the order belongs to the signed-in customer |
| What can the output render? | Markdown images load from any domain | Disable or allow-list image and link domains |
| What happens to conversation logs? | Logs contain addresses and order details | Minimise, protect and set retention |
| Can a user run up cost? | No limit on message length or rate | Rate limits and token caps |
