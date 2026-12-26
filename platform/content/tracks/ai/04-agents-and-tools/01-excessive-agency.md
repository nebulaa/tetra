---
title: Excessive agency
level: intermediate
needs: [prompt-injection.indirect-injection]
summary: |
  Excessive agency is an LLM system that can do more than its task requires. OWASP breaks it
  into three kinds. Excessive functionality is tools the agent did not need, excessive
  permissions is tools that reach more than they should, and excessive autonomy is consequential
  actions taken without a human. None of these is a bug in the model. They are design choices
  that decide how much damage a wrong or manipulated output can cause.
sheets: [AI_Agent_Security_Cheat_Sheet.md]
resources:
  - {title: "LLM03 Excessive Agency", url: "https://genai.owasp.org/llm2026/llm032026-excessive-agency/", type: doc, source: OWASP}
  - {title: "AI Agent Security Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html", type: doc, source: OWASP}
  - {title: "Agentic AI, threats and mitigations", url: "https://genai.owasp.org/resource/agentic-ai-threats-and-mitigations/", type: doc, source: OWASP}
opener: >-
  You hire a temporary helper to sort your letters. You give them the key to the letter box, your bank card and
  the code to the safe, since that is the easiest. What could go wrong, even if the helper is honest?
ideas:
  - id: can-means-will
    title: What decides the damage
    idea: >-
      What the agent can do, and not what it was told to do. A mistake or a hidden instruction can use every
      tool that is there.
  - id: three-kinds
    title: Three kinds of too much
    idea: >-
      Too many tools, tools with too many rights, and too much done without asking.
  - id: narrow-tools
    title: What a good tool looks like
    idea: >-
      It does one thing. 'Cancel this booking' and not 'run this SQL'. Then it cannot be turned into something
      else.
  - id: whose-rights
    title: In whose name it acts
    idea: >-
      With the rights of the person who asks, and not with a shared account that may do everything. The program
      decides whose rights, never the model.
  - id: undo-decides
    title: When it should ask
    idea: >-
      Look at whether it can be undone and whom it reaches. Reading can go ahead. Deleting, paying and sending
      need a person.
  - id: rules-in-code
    title: Where the limits are
    idea: >-
      In the program that carries out the call. A limit in the prompt is a wish.
checks:
  - q: What are the three kinds of excess in excessive agency?
    a: Excessive functionality, excessive permissions and excessive autonomy.
  - q: Why is a narrow tool safer than a general one?
    a: A tool that does one specific thing cannot be steered into doing something else, while a general tool such as run SQL or run shell can do anything its credentials allow.
boss:
  questions:
    - ideas: [three-kinds, can-means-will]
      q: Explain the three root causes of excessive agency with an example of each.
      rubric:
        - Excessive functionality, such as an agent that only needs to read mail also having a delete tool
        - Excessive permissions, such as a tool connecting to a database with write access when it only reads
        - Excessive autonomy, such as sending payments or emails without user confirmation
        - Notes these are design decisions and not model flaws
      followups:
        - Which of the three is cheapest to fix in an existing system?
    - ideas: [narrow-tools, whose-rights]
      q: You are reviewing an agent's tool list. What do you look for?
      rubric:
        - Tools that are not needed for the stated task
        - Open-ended tools such as shell, SQL or HTTP request that could be replaced with specific ones
        - The identity and scope each tool uses, and whether it is the user's or a shared service account
        - Which tools have side effects, and whether those require approval and are logged
      followups:
        - How would you replace a run SQL tool for a reporting assistant?
    - ideas: [undo-decides]
      q: How do you decide how much autonomy an agent should have?
      rubric:
        - By the reversibility and impact of the actions it can take
        - Read-only and easily undone actions can run without approval
        - Irreversible, external or high-value actions need human confirmation or hard limits
        - Autonomy can expand as evidence of safe behaviour accumulates, with monitoring and a way to stop it
      followups:
        - Give an example of an action that looks harmless but is hard to reverse.
    - ideas: [rules-in-code, whose-rights]
      q: >-
        The instructions of a support agent say "Only give refunds up to 50 euros, and only for the customer's own orders." Somebody receives 900 euros. How do you make this rule hold?
      rubric:
        - The rule was only a text, which the model can overlook or be talked out of
        - The refund tool checks the amount and the owner of the order itself
        - It takes the customer from the login, and not from the model's arguments
        - Adds a limit per day, and sends larger amounts to a person
        - The text may stay, so that the agent explains the rule properly
      followups:
        - Somebody asks for 49 euros twenty times. What now?
    - ideas: [can-means-will, undo-decides]
      q: >-
        "Our model is very good and has never done anything stupid in tests." The team wants to give it write access to production. What do you reply?
      rubric:
        - Tests show what usually happens, and this is about the worst case
        - Text from outside can steer it, whatever its quality
        - Even an honest mistake cannot be undone if there is no copy
        - Offers a way, such as suggestions first, then small reversible actions, then more with experience
      followups:
        - After three months without a mistake, what would you allow?
    - move: spot
      ideas: [three-kinds, narrow-tools, whose-rights]
      q: >-
        This agent helps patients to change their own bookings in a chat. Mark what gives it more power than this task needs.
      exhibit:
        title: Tools of the booking helper
        language: yaml
        text: |
          agent: booking-helper
          users: patients, signed in
          tools:
            - name: list_my_bookings
              patient: taken from the session
              rights: read
            - name: change_date
              arguments: [booking_id, new_date]
              checks: booking belongs to the session's patient
            - name: refund
              arguments: [patient_id, amount]
              account: finance-service
            - name: run_query
              arguments: [sql]
              rights: read and write, whole database
            - name: send_message
              to: the session's patient only
              approval: none
          limits:
            steps: 12
            minutes: 3
      problems:
        - find: 'arguments: [patient_id, amount]'
          why: >-
            The model names the patient and any amount. Whoever steers the model sends money to anybody. Take the patient from the session, and limit the amount in code.
        - find: 'account: finance-service'
          why: >-
            A shared account that can pay everybody. The call should be limited to this patient's own booking.
        - find: 'arguments: [sql]'
          why: >-
            This one tool can do everything the others were kept from doing. Remove it, or replace it with single, fixed questions.
---
## Can means will

An assistant that only talks can say something stupid. An **agent** has tools, and can **do** something stupid.

Then one question decides everything. Not "what did we tell it?" but "**what can it do?**" Sooner or later, it will do something you did not intend. By an honest mistake, or because a text it was reading told it to. Whatever tools are there will be used.

OWASP calls this **excessive agency** and has it in third place on its list for 2026.

## Three kinds of too much

| | Example | Instead |
|---|---|---|
| **Too many tools** | Is meant to read mail, and can delete it too | Only the reading tool |
| **Too many rights** | Reads one table with an account that may write to all | An account that can read this table |
| **Too much alone** | Pays bills without asking | Prepares them, and a person confirms |

None of them is a flaw in the model. A better model does not help. They are **your** decisions.

## A good tool is narrow

```
run_sql(query)                    can do everything
get_order(order_id)               can do one thing
```

Tools such as "run a command", "ask the database" or "fetch this address" are practical while building. They are also universal. Every rule you make for the other tools can be bypassed through them.

Better have ten small tools than one big one. And put away those that nobody uses any more.

## In whose name?

If a patient asks the agent for bookings, it should see **what this patient may see**. Not what the program may see.

- The person comes from the **login**.
- The tool layer adds it. **The model does not get to fill it in.**
- If the model can write `patient_id=1043`, somebody will talk it into writing `1044`.

## When should it ask?

| | Can be undone | Cannot be undone |
|---|---|---|
| **Stays inside** | Go ahead | Ask, or make a copy first |
| **Reaches others** | Limit it, and tell people | Always ask |

Be careful with "can be undone". A sent mail cannot be. Neither can a published page that somebody has read, nor a price that was wrong for an hour.

You can allow more as you gain experience. Begin with **suggestions**, then small things, and always keep a way to stop it.

## Rules live in code

"Refunds only up to 50 euros" in the prompt is a wish. The model usually follows it.

"If amount > 50, refuse" in the tool is a rule. Put every limit that matters **there**, where the call is carried out. The model may know the rule too, so that it can explain it kindly.

## In a review

1. List all the tools. Which one is not needed for the task?
2. Which one is universal?
3. With whose rights does each act?
4. What is the worst thing it could do in one minute, and can it be undone?
5. Which limits exist only in the prompt?
