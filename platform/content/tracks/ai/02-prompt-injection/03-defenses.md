---
title: Injection defenses
level: advanced
needs: [prompt-injection.indirect-injection]
summary: |
  No known technique reliably stops prompt injection against an adaptive attacker. Filters,
  classifiers, delimiters and stern system prompts lower the success rate and should be used,
  but a defence that works 99 percent of the time is a failing grade when the attacker gets
  unlimited tries. Real protection comes from architecture. Give the model as little privilege
  as possible, keep untrusted content away from components that hold tools or secrets, require
  human approval for consequential actions, and make sure a hijacked model cannot move data out.
sheets: [LLM_Prompt_Injection_Prevention_Cheat_Sheet.md, AI_Agent_Security_Cheat_Sheet.md]
resources:
  - {title: "Design patterns for securing LLM agents against prompt injections", url: "https://arxiv.org/abs/2506.08837", type: paper, source: Beurer-Kellner et al.}
  - {title: "Defeating prompt injections by design (CaMeL)", url: "https://arxiv.org/abs/2503.18813", type: paper, source: Debenedetti et al.}
  - {title: "LLM Prompt Injection Prevention Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html", type: doc, source: OWASP}
  - {title: "Prompt injection, a series of posts", url: "https://simonwillison.net/series/prompt-injection/", type: doc, source: Simon Willison}
  - {title: "garak, an LLM vulnerability scanner", url: "https://github.com/NVIDIA/garak", type: tool, source: NVIDIA}
opener: >-
  A vendor offers a filter that catches 99 out of 100 prompt injection attempts. Your assistant can read
  customer records and send email. Do you buy it, and is the problem then solved?
ideas:
  - id: odds-not-boundary
    title: What a 99 percent filter is worth
    idea: >-
      It stops accidents and lazy attackers and tells you someone is trying. An attacker who can retry will find
      the remaining one percent, so it cannot be what your safety rests on.
  - id: assume-success
    title: The question to design for
    idea: >-
      Ask what happens when an injection works, not only how to stop it. A tool the model does not have cannot
      be misused, and a check in code cannot be talked round.
  - id: least-privilege
    title: Making a hijack boring
    idea: >-
      Give narrow tools, limited to the user's own access, reading only where that will do. Keep private data,
      strangers' content and ways out from meeting in one place.
  - id: isolation
    title: Keeping untrusted text away from decisions
    idea: >-
      Fix the plan before reading anything untrusted, or let a model without tools read it and hand back values
      the acting model never sees as text. You pay with flexibility.
  - id: approval
    title: When asking a person works
    idea: >-
      Ask rarely, for actions that matter, and show the real recipient, amount or command from trusted code.
      Asked too often or shown the model's own summary, people approve anything.
  - id: test-the-impact
    title: What to test
    idea: >-
      Replay known attacks to catch things getting worse. Then assume the model is hijacked and check what it
      can actually reach and send, because that part is under your control.
checks:
  - q: Why is a filter that blocks 99 percent of injection attempts not a sufficient defence?
    a: >-
      An attacker can retry and adapt until they find an input in the remaining 1 percent. Security
      controls need to hold against the worst case, not the average case.
  - q: What is the dual LLM pattern?
    a: >-
      A privileged model that has tools never sees untrusted content. A separate quarantined model
      processes untrusted content and has no tools. The privileged model handles the quarantined
      model's output only as opaque values, not as text it reads.
  - q: Which kind of control gives a guarantee instead of a probability?
    a: An architectural one enforced in code, such as the model simply not having a tool, or a tool refusing an action the user is not authorized for.
boss:
  questions:
    - ideas: [odds-not-boundary]
      q: Explain why probabilistic defences such as classifiers and prompt hardening cannot be the main defence against prompt injection.
      rubric:
        - They reduce the success rate but do not reduce it to zero
        - An attacker is adaptive and can try many variations until one works
        - The space of possible inputs is effectively unbounded, so known attacks do not cover future ones
        - A security boundary must hold in the worst case, so these are useful layers but not the boundary
      followups:
        - If they cannot be the main defence, why deploy them at all?
    - ideas: [isolation, least-privilege]
      q: Describe two architectural patterns that limit what a successful injection can do, and the cost of each.
      rubric:
        - A first valid pattern, such as least-privilege tools scoped to the user, or the action-selector pattern where untrusted content never returns to the planning model
        - A second valid pattern, such as dual LLM or plan-then-execute, where the plan is fixed before untrusted content is read
        - Human approval for consequential actions as a further option or one of the two
        - Names the cost, such as reduced flexibility, more engineering, latency or approval fatigue
      followups:
        - Which pattern would you pick for a research agent that browses the web and writes a report?
    - ideas: [approval]
      q: >-
        Human-in-the-loop approval is often proposed as the fix. What makes an approval step effective,
        and how does it fail?
      rubric:
        - It should be reserved for consequential or irreversible actions, so it stays meaningful
        - The user must see exactly what will happen, in a display the model's output cannot manipulate
        - It fails through approval fatigue when prompts are too frequent
        - It fails when the request is misleading or too complex for the user to judge
      followups:
        - How would you decide which actions need approval in a coding agent?
    - ideas: [assume-success, least-privilege]
      q: >-
        You review an assistant that summarises support tickets and can close them, change a customer's email address and
        issue refunds. You may change the design and not the model. What do you change, and why?
      rubric:
        - Tickets are written by outsiders, so assume one of them will take control of the model
        - Remove tools the summary does not need, such as changing an email address, which would let an attacker take over an account
        - Refunds need a limit in the refund code and a person's approval that shows the real amount and customer
        - The tools act only on the customer who owns the ticket, enforced in code
      followups:
        - What can an attacker still do in your design, and is that acceptable?
    - ideas: [test-the-impact, odds-not-boundary]
      q: >-
        A team shows you a report: 500 injection attempts, none succeeded. They ask you to sign off their agent. What does the
        report tell you, what does it not, and what else would you test?
      rubric:
        - It shows resistance to those particular attempts and is useful for noticing when a change makes things worse
        - It does not show how the agent does against someone who adapts to it
        - Test the impact, by assuming the model does what the attacker wants and trying to reach and send out data
        - Repeat the tests when the model, the prompts or the tools change
      followups:
        - How would you test the impact without needing an injection that works?
    - move: spot
      ideas: [approval, least-privilege, assume-success]
      q: >-
        This agent reads incoming invoices and pays them. A person has to approve each payment. Mark the lines that would let
        a malicious invoice get paid anyway.
      exhibit:
        title: pay_invoices.py
        language: python
        text: |
          def handle(invoice_text):
              plan = model.chat(SYSTEM, invoice_text, schema=PAYMENT)
              supplier = suppliers.find(plan["supplier_id"])
              if supplier is None:
                  return reject("unknown supplier")

              account = plan["bank_account"]
              amount = Decimal(plan["amount"])
              if amount <= 0:
                  return reject("bad amount")

              approved = ask_person(message=plan["summary"])
              if approved or plan["already_approved"]:
                  bank.pay(account, amount)
                  audit.record(supplier.id, account, amount)
      problems:
        - find: 'account = plan["bank_account"]'
          why: >-
            The account comes from the invoice by way of the model, so an attacker can name their own. It should be the one on
            file for the supplier.
        - find: 'approved = ask_person(message=plan["summary"])'
          why: >-
            The person sees a summary the invoice could have shaped. Trusted code should show the real supplier, account and
            amount.
        - find: 'if approved or plan["already_approved"]:'
          why: >-
            The model can say that approval was already given, and then nobody is needed. Only the person's answer may count.
---
## The uncomfortable starting point

There is no known way to make a model reliably ignore instructions in untrusted text. Every proposed fix that operates on the model's input or behaviour has been bypassed by adaptive attacks. Plan on that remaining true.

This changes the question from "how do we stop injection" to "what happens when it succeeds".

## Why 99 percent is not enough

In most engineering, 99 percent is good. In security the attacker chooses the input and can try again. A filter that stops 99 of 100 attempts stops an attacker for about a hundred tries. Automated tools make thousands.

Probabilistic defences are still worth having. They stop casual and accidental cases, raise the attacker's cost, and produce alerts. They are a layer, and should never be the boundary.

## Probabilistic layers

**Prompt hardening.** Clear instructions, delimiters or tags around untrusted content, reminders after it, telling the model the content is data. Helps the model in the benign case. Easily defeated on purpose.

**Input and output classifiers.** A separate model or rule set flags likely injections or policy violations. Useful signal. Can be evaded with novel phrasing, and has false positives that annoy real users.

**Model-level robustness.** Newer models are trained to resist injection and are measurably better. Better is not immune.

**Sanitising content.** Stripping hidden text, markup and unusual Unicode from fetched content removes some hiding places.

## Architectural controls

These limit the *consequence* of a hijacked model and can be enforced in code.

### Least privilege

The most effective control and the least glamorous.

- Give the model only the tools the task needs.
- Scope each tool: read-only where possible, limited to specific resources.
- Run tools with the **user's** authorization, not a service account's.
- Prefer narrow tools (`get_order_status(order_id)`) to general ones (`run_sql(query)`).

A model that has no way to send email cannot be tricked into sending email.

### Break the dangerous combination

Private data, untrusted content, external communication. Design so that no single context has all three. An agent that browses the web does not also get the mailbox. An agent with the mailbox cannot make arbitrary outbound requests.

### Human approval

Require confirmation for consequential actions: sending, paying, deleting, changing permissions, publishing.

For approval to work:

- It must be **rare**, or users click through without reading.
- It must show **what will actually happen**: the exact recipient, amount, command.
- The display must come from **trusted code**, not from model-generated text that an injection could shape.

### Isolation patterns

Research has produced several designs that give stronger guarantees by restricting how untrusted text can influence actions.

- **Action selector.** The model picks from a fixed set of actions and never sees their results. No feedback loop means nothing to inject through.
- **Plan then execute.** The model writes the full plan of tool calls *before* reading any untrusted content. Content can affect the data flowing through the plan, but not which actions are taken.
- **Dual LLM.** A *privileged* model plans and calls tools but never reads untrusted content. A *quarantined* model reads untrusted content and has no tools. Results pass between them as opaque variables the privileged model cannot read.
- **Capability tracking.** A further step tracks where each value came from and enforces policies on where it may flow, such as "data derived from an untrusted page may not be used as an email recipient".

All of them trade flexibility for safety. An agent that must decide its next step based on what it just read is exactly the agent these patterns restrict.

### Output handling

- Encode model output before rendering.
- Allow-list domains for images and links.
- Validate tool arguments against a schema and against business rules.

### Sandboxing

If the model produces code or commands, run them in an environment with no credentials, no access to sensitive files, and restricted network egress.

## Detection and response

- Log prompts, retrieved sources, tool calls and outcomes, with the user and session.
- Alert on unusual tool sequences, repeated classifier hits and unexpected outbound destinations.
- Have a way to stop an agent and to revoke what it holds.

## Testing

- Maintain a suite of injection cases for your application and run it on every change to prompts, tools or models.
- Use scanners and red-teaming tools to widen coverage.
- Test the **impact** controls, not only the model: with injection assumed successful, can the agent actually reach and export data?

A pass on the first kind of test tells you about today's known attacks. A pass on the second tells you about your architecture, which is the part you control.

## Choosing for a real system

| Application | Reasonable position |
|---|---|
| Chatbot, no tools, no private data | Output handling, monitoring. Injection is low impact. |
| RAG over internal documents | Access-controlled retrieval, restricted rendering, no outbound tools |
| Assistant with read access to private data | No untrusted content in the same context, or no outbound channel |
| Agent that takes actions | Least-privilege tools, approval for consequential actions, isolation pattern where feasible, sandbox |

State the residual risk plainly. "A successful injection can cause the agent to read any document this user can read, and cannot send it anywhere" is a position a risk owner can accept or reject. "We have a strong system prompt" is not.
