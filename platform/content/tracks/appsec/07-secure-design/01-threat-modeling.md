---
title: App threat modeling
level: intermediate
needs: [access-control.tenant-isolation]
summary: |
  Threat modeling means thinking about what could go wrong before building it. Four questions are enough: what are we working on, what can go wrong, what
  will we do about it, and did we do a good enough job. Draw how data moves, look at the places where trust changes, collect threats with a list such as
  STRIDE, choose the few that matter, and leave with tasks and owners. An hour with the right people beats a long document.
sheets: [Threat_Modeling_Cheat_Sheet.md, Abuse_Case_Cheat_Sheet.md, Attack_Surface_Analysis_Cheat_Sheet.md]
resources:
  - {title: "Threat Modeling Manifesto", url: "https://www.threatmodelingmanifesto.org/", type: doc, source: Threat Modeling Manifesto}
  - {title: "Threat Modeling Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html", type: doc, source: OWASP}
  - {title: "OWASP Threat Dragon", url: "https://owasp.org/www-project-threat-dragon/", type: tool, source: OWASP}
opener: >-
  Your team wants to let customers upload a logo that will be shown on their public page. Nothing is built yet. What could go wrong? Name whatever comes
  to mind.
ideas:
  - id: four-questions
    title: The whole method
    idea: >-
      What are we working on? What can go wrong? What are we going to do about it? Did we do a good enough job? Everything else is a help for answering
      these.
  - id: draw-it-first
    title: Why begin with a drawing
    idea: >-
      People in the same team picture different systems. A sketch of who sends what to whom, and where it is kept, shows that within ten minutes and
      often finds the first problem.
  - id: where-trust-changes
    title: Where to look hardest
    idea: >-
      At the lines where data crosses from somebody you trust less to somebody you trust more. The browser and the server, two customers, your system and a
      partner's.
  - id: a-list-against-blindness
    title: How to find more than the obvious
    idea: >-
      Go through a list for each part. STRIDE asks about pretending, changing, denying, leaking, blocking and gaining rights. The list prompts you, and it is not a
      form to fill in.
  - id: choose-and-assign
    title: What must come out
    idea: >-
      A few decisions. Each threat that matters is removed, reduced, handed to somebody or knowingly accepted, with a name and a date. Without that, it was a nice
      conversation.
  - id: small-and-often
    title: When and how much
    idea: >-
      Early, briefly, and again when something important changes. An hour for each larger feature beats a week once a year.
checks:
  - q: What are the four questions of threat modeling?
    a: What are we working on? What can go wrong? What are we going to do about it? Did we do a good enough job?
  - q: What is a trust boundary?
    a: A line where data passes between parts that trust each other differently, such as from a browser to a server.
  - q: What do the letters of STRIDE stand for?
    a: Spoofing, tampering, repudiation, information disclosure, denial of service and elevation of privilege.
boss:
  questions:
    - ideas: [four-questions, draw-it-first]
      q: >-
        You have one hour with five engineers who have never done this. Plan the hour, minute by minute if you like.
      rubric:
        - Spends the first part on a drawing that all agree on, and on what would be worst
        - Lets the engineers find the threats and asks questions, instead of giving a lecture
        - Leaves time to choose the most important ones, with a name for each
        - Avoids special words and long forms, and ends with a few tasks where the team already keeps its work
      followups:
        - One of them says that it is a waste of time. What do you answer?
    - ideas: [where-trust-changes, a-list-against-blindness]
      q: >-
        Take this feature: customers upload a logo, the server makes it smaller, and it appears on a public page. Draw it in words and find at least six threats.
      rubric:
        - Describes the path from the browser through the server and image program to storage and the public page
        - Names the crossing from customer to server as the most important boundary
        - Finds different kinds, such as a harmful file in the image program, script in an SVG, replacing somebody else's logo, enormous files and offensive content
        - Gives a sensible first measure for some of them
      followups:
        - Which of your six would you fix before launch?
    - ideas: [choose-and-assign]
      q: >-
        The session produced 45 threats. The team groans. How do you get to something useful?
      rubric:
        - Orders roughly by how easily and how badly, without false precision
        - Groups those with one common cause, so that one change removes several
        - Decides for each important one to remove, reduce, pass on or accept, with a name
        - Writes the rest down in brief and lets it go for now
      followups:
        - Who may accept a risk on behalf of the company?
    - ideas: [small-and-often, four-questions]
      q: >-
        How do you decide which changes need a threat model, in a company that releases thirty times a day?
      rubric:
        - Chooses by a few signals, such as new kinds of data, new outside parties, login, money or files from strangers
        - Lets teams decide themselves with a short list of questions
        - Uses a short note in the design for smaller things and a meeting for the big ones
        - Looks at past incidents to see whether the signals were right
      followups:
        - What would make you go back to an old model?
    - move: spot
      ideas: [where-trust-changes, draw-it-first, a-list-against-blindness]
      q: >-
        This is the design note for a new feature. Mark the statements that hide a threat behind an assumption.
      exhibit:
        title: Design note, results by link
        language: text
        text: |
          Goal: a clinic sends a patient a link to a test result.
          1. The doctor chooses "Share" and enters the patient's mobile number.
          2. The server creates a link with a random 128-bit value and sends it by text message.
          3. Opening the link shows the result. No login is needed, since only the patient has the link.
          4. The link stops working after seven days or when the doctor cancels it.
          5. The page loads the chat widget, as all our pages do.
          6. Each opening is recorded with time and address.
          7. The number comes from the patient's record, so it is always right.
          8. The result is stored encrypted, as today.
      problems:
        - find: '3. Opening the link shows the result. No login is needed, since only the patient has the link.'
          why: >-
            Links are forwarded, previewed by apps, seen on a locked screen and stored in histories. For a medical result, ask for something more, such as a date of
            birth or a code.
        - find: '5. The page loads the chat widget, as all our pages do.'
          why: >-
            Another company's script runs on a page with medical data, and can read it, the secret address included.
        - find: '7. The number comes from the patient''s record, so it is always right.'
          why: >-
            Numbers change hands and are mistyped. The message may go to a stranger, and step 1 even lets the doctor type one in.
    - ideas: [four-questions, small-and-often, choose-and-assign]
      q: >-
        Six months after a threat model, there is an incident in exactly that feature. How do you use the old model, and what does the incident say about it?
      rubric:
        - Looks whether the threat was found, dismissed or never thought of, since each means something different
        - Checks whether the agreed measures were really built, and whether the system had changed since
        - Does not look for somebody to blame, and improves questions and signals
        - Adds what was learned to the model and to the list of questions for others
      followups:
        - The threat was on the list, accepted by a manager who has left. What now?
---

## Think first

A flaw in the plan costs an hour to fix on the whiteboard and a quarter once customers depend on it. **Threat modeling** is a serious name for asking "what could go wrong?" early, together, with a little order.

Four questions, from the people who do it most:

1. **What are we working on?**
2. **What can go wrong?**
3. **What are we going to do about it?**
4. **Did we do a good enough job?**

That is the method. The rest of this page helps with the answers.

## 1. What are we working on?

Draw it. Boxes for things that do something, cylinders for stored data, arrows for data that moves. A photo of the whiteboard is good enough.

```
 customer ──logo──▶ │ web server ──▶ image program ──▶ storage ──▶ │ ──▶ public page
                    │                                               │
              trust boundary                                  trust boundary
```

The **trust boundary** is the most important line. On the left sits someone who can send you whatever they like. Look hardest where arrows cross it:

- browser to server
- one customer to another
- your system to a partner's, in both directions
- an ordinary user to an administrator

Often the drawing itself finds the first problem: "Wait, why does that go straight to the database?"

## 2. What can go wrong?

Start with free thoughts. Then use a list, because people only see what they have met before. **STRIDE** is the best known:

| | Asks | With the logo |
|---|---|---|
| **S**poofing | Can someone pretend to be another? | Upload in another customer's name |
| **T**ampering | Can someone change something? | Replace somebody else's logo |
| **R**epudiation | Can someone deny it later? | "We never uploaded that picture" |
| **I**nformation disclosure | Can something leak? | The photo contains the place where it was taken |
| **D**enial of service | Can someone stop it? | A picture of 50,000 × 50,000 pixels |
| **E**levation of privilege | Can someone gain rights? | A crafted file takes over the image program |

Use it as a prompt. Not every box needs an entry.

Another good way is to play a **person**: a curious customer, an angry former employee, a competitor, a thief who wants money. What would they do on Monday?

And question every sentence that contains "only", "always" or "nobody would".

## 3. What will we do?

You will find more than you can fix. For each threat that matters, choose:

- **Remove it**, often by leaving something out. Do we need SVG?
- **Reduce it.** Run the image program in a box without network.
- **Hand it over.** Let a service handle card payments.
- **Accept it**, knowingly, by somebody who may decide that, written down with a date.

Prefer a change that removes several at once. Then turn the result into tasks **where the team keeps its work**, with names. A document of its own is where threat models go to die.

## 4. Did we do a good enough job?

Were the measures built? Did the system turn out as drawn? Did an incident come from somewhere we had not thought of? Then add that question to your list.

## Making it a habit

- **An hour** with the people who build it, before they build it. You ask, they answer. They know the system better than you.
- **For the changes that matter**: new kinds of data, new outside parties, login, money, files from strangers.
- **Look at it again** when something important changes.
- For small things, two sentences in the pull request are enough: "What could go wrong? What did we do about it?"

A perfect model of last year's system is worth less than a rough one of today's.

## In a review

1. Do we have a drawing on which all agree?
2. Which arrows cross a trust boundary?
3. Which sentences rest on "only the patient has the link"?
4. Which threats did we accept, and who decided?
5. Have the agreed tasks been done?
