---
title: Sandboxing and human oversight
level: advanced
needs: [agents-and-tools.excessive-agency]
summary: |
  When an agent can run code or take actions, containment decides the worst case. A sandbox
  limits what the agent can reach, covering filesystem, network and credentials, so mistakes
  and hijacks stay inside it. Human oversight covers what a sandbox cannot, with approval for
  consequential actions, visibility into what the agent is doing, and a way to stop it. The
  design problem is placing approvals where they matter, since too many get clicked through.
sheets: [AI_Agent_Security_Cheat_Sheet.md]
resources:
  - {title: "AI Agent Security Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html", type: doc, source: OWASP}
  - {title: "Building effective agents", url: "https://www.anthropic.com/engineering/building-effective-agents", type: doc, source: Anthropic}
  - {title: "gVisor, an application kernel for containers", url: "https://gvisor.dev/docs/", type: tool, source: gVisor}
opener: >-
  A learner driver drives best in an empty car park. Later, a teacher sits beside them with a brake of their
  own. What do these two ideas do, and why do you need both?
ideas:
  - id: walls-hold
    title: Why build a sandbox
    idea: >-
      It decides the worst case. Inside it, the agent may be wrong or taken over, and nothing outside breaks.
  - id: three-walls
    title: The three walls
    idea: >-
      Which files it sees, where it can connect, and which keys it has. If one wall is missing, the other two
      are worth much less.
  - id: ask-seldom
    title: How to make approvals count
    idea: >-
      Ask seldom, and only about what matters. Who has to click fifty times a day no longer reads.
  - id: show-the-real-thing
    title: What an approval must show
    idea: >-
      The real action with its real values, shown by the program. Not a summary the model has written. And the
      approval holds only for exactly this.
  - id: stop-and-undo
    title: For when it goes wrong
    idea: >-
      A button that stops it at once, limits on steps, time and money, and a way to undo what it did.
  - id: leave-a-trail
    title: What to write down
    idea: >-
      Who gave the task, what the agent read, which tools it called with which values, and who approved.
checks:
  - q: What three things should an agent sandbox restrict?
    a: Filesystem access, network access and the credentials available inside it.
  - q: What is approval fatigue?
    a: When a user is asked to approve so often that they stop reading and approve everything, which removes the protection the approval was meant to give.
boss:
  questions:
    - ideas: [three-walls, walls-hold]
      q: What does a good sandbox for a code-executing agent look like?
      rubric:
        - An isolated environment such as a container or microVM, separate from the user's machine and data
        - No long-lived credentials inside, with only scoped short-lived tokens when needed
        - Network egress denied by default or restricted to an allow-list
        - Limited filesystem scope and resource limits, and the environment is disposable
      followups:
        - Why is network egress the control people most often leave open, and what does it cost them?
    - ideas: [ask-seldom, show-the-real-thing]
      q: How do you design human approval so it protects users instead of annoying them?
      rubric:
        - Reserve approval for consequential, irreversible or external actions
        - Let safe, reversible actions run automatically
        - Show the exact action and its parameters in trusted interface, not model-written text
        - Offer scoped standing permissions so repeated safe actions do not prompt each time
      followups:
        - How could an injected instruction manipulate what the user sees in an approval prompt?
    - ideas: [leave-a-trail]
      q: What should be logged for an autonomous agent, and why?
      rubric:
        - The initiating user and the task given
        - Each tool call with arguments and results, and the content sources read
        - Approvals requested and granted
        - This supports incident investigation, attribution and detecting abnormal behaviour
      followups:
        - How do you attribute an action to the agent versus the human who started it?
    - ideas: [walls-hold, three-walls]
      q: >-
        A coding agent runs in a container. The project folder is mounted, the network is open so that it can fetch packages, and the engineer's cloud keys are set as variables "because the tests need them". What is this
        sandbox worth?
      rubric:
        - It protects the engineer's other files, and that is about all
        - With keys and an open network, it can change the cloud or send the keys away
        - Changes in the project folder reach the outside, for example through scripts that somebody runs later
        - Gives keys only for a test account, limits the network to the package source, and has changes reviewed before they are used
      followups:
        - The tests really do need a cloud. What do you offer?
    - ideas: [stop-and-undo, ask-seldom]
      q: >-
        During the night, an agent has changed 4,000 records, and 300 of them wrongly. Nobody had to approve anything, since each single change was small. What was missing?
      rubric:
        - A limit on the total, so that many small changes count as a big one
        - An alarm or a stop at an unusual number
        - A trial run that first shows what would be changed
        - A way to undo them, for example a record of the old values
        - A person who approves the plan, and not each single record
      followups:
        - How do you find the 300 among the 4,000?
    - move: spot
      ideas: [three-walls, show-the-real-thing, stop-and-undo]
      q: >-
        This is the setup for an agent that repairs small bugs by itself. Mark what makes the sandbox or the approval weaker than it looks.
      exhibit:
        title: Setup of the bug fixer, acme/platform
        language: yaml
        text: |
          sandbox:
            type: micro virtual machine, new for each task
            files: copy of the repository
            network: open
            keys:
              - read-only token for this repository
              - PROD_DB_URL, to understand bug reports better
            limits: {minutes: 30, spend: 5 USD}
          result:
            as: pull request, reviewed by a person
          approval_needed_for:
            - adding a package
            - changing a workflow
          approval_dialog:
            text: "{model_summary}"
            buttons: [Allow, "Allow everything from now on"]
          stop_button: yes
          log: task, tool calls, approvals
      problems:
        - find: 'network: open'
          why: >-
            Everything the agent can read can be sent anywhere. Allow the package source and the code platform, and nothing else.
        - find: '- PROD_DB_URL, to understand bug reports better'
          why: >-
            Real customer data in a sandbox that reads bug reports from strangers. Give it a small set of invented data.
        - find: 'text: "{model_summary}"'
          why: >-
            The model describes its own action. If it was taken over, so is the description. Show the real command and the real change.
        - find: '"Allow everything from now on"'
          why: >-
            One click, and there are no more approvals. Offer at most to allow this one kind of action for this one task.
---
## The car park and the second brake

A learner driver begins in an empty car park. Whatever happens, nobody gets hurt. That is a **sandbox**. Later, on the road, a teacher sits beside them with a brake of their own. That is **oversight**.

The car park does not help on the road, and the teacher cannot brake for every little thing. You need both.

## Three walls

A sandbox is a closed room in which the agent works. It has three walls:

| Wall | Question | Good |
|---|---|---|
| **Files** | What can it see and change? | A copy of the project, and nothing else |
| **Network** | Where can it connect? | A short list |
| **Keys** | What can it sign in to? | Short-lived, for this task only |

They only hold **together**. With open files and a closed network, it can break things and give nothing away. With closed files and an open network, it can send away what it has been given. With a production key in its pocket, the walls do not matter, since it leaves through the front door.

The **network** is the one most often left open, "because it has to fetch packages". It is also the one through which data gets out.

How thick should the wall be? For your own code, a container may do. For code that a model has written after reading foreign text, take a **virtual machine** or something similar. And throw it away after each task.

Mind what comes **out**. The result is a change to code that somebody runs later with all their rights. So it goes through a review like any other.

## Asking so that it helps

Imagine a dialog that appears fifty times a day. After an hour, you press "Allow" before you have read it. This is **approval fatigue**, and then the approval is only decoration.

- **Ask seldom.** Reading and testing in the sandbox needs no question. The better the walls, the fewer the questions.
- **Ask about the right things.** What reaches others, cannot be undone, or costs money.
- **Show the real thing.** The command, the recipient, the amount, by the program itself. If the **model** writes the text, a hijacked model describes something harmless.
- **Bind the approval.** To exactly this action with these values, for a short time, and once.
- **Many small ones are a big one.** Four thousand tiny changes need an approval for the plan.

## Brake and reverse gear

- **Limits** on steps, time and money. An agent that goes round in circles does not get tired.
- A **stop button** that really stops, tools that are already running included.
- **Undoing.** Work on copies, keep the old values, delete later.

Practise it. Stop an agent in the middle of a task and see what is left behind.

## The trail

When something strange has happened, you want to know:

1. **Who** gave the task, and what was it?
2. **What had it read** before it did that?
3. **Which tool**, with which values and which result?
4. **Who approved**, and what did they see?

The second is often forgotten, and is the most important when an instruction came from outside. Note also whether a person or the agent acted. "Ana's account did it" is not enough if Ana was asleep.

## In a review

1. Which files, addresses and keys does it have, and what for?
2. What could leave the sandbox, and through which wall?
3. How often do people get asked, and do they still read?
4. Does the dialog show the real action?
5. Have we ever stopped it and undone something?
