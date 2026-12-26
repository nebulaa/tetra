---
title: AI incident response
level: architect
needs: [secure-engineering.logging-monitoring]
summary: |
  AI incidents repeat a small number of patterns. Data leaves through an assistant that
  rendered an attacker's link, a chatbot makes a commitment the company has to honour, an agent
  with too much access destroys something, a retrieval system shows users documents they should
  not see, employees paste confidential material into a public tool. Responding uses the normal
  incident process with additions. You need the prompts, sources and tool calls to reconstruct
  what happened, and a way to disable a tool, a data source or the feature quickly.
resources:
  - {title: "AI Incident Database", url: "https://incidentdatabase.ai/", type: doc, source: Responsible AI Collaborative}
  - {title: "MITRE ATLAS, including case studies of real attacks", url: "https://atlas.mitre.org/", type: doc, source: MITRE}
  - {title: "GenAI Incident Response Guide", url: "https://genai.owasp.org/resource/genai-incident-response-guide-1-0/", type: doc, source: OWASP}
  - {title: "EchoLeak, a zero-click prompt injection in a production system", url: "https://arxiv.org/abs/2509.10540", type: paper, source: Reddy and Gujral}
  - {title: "Incident Response Recommendations, SP 800-61 Rev. 3", url: "https://csrc.nist.gov/pubs/sp/800/61/r3/final", type: paper, source: NIST}
opener: >-
  Your company's chatbot has promised a customer a refund that does not exist. The customer has a screenshot. Is
  this a security incident? What do you do now?
ideas:
  - id: few-patterns
    title: What happens again and again
    idea: >-
      Data goes out through the answer, an agent destroys something, the search shows too much, people paste
      secrets, the bot promises too much.
  - id: cause-is-design
    title: Where the cause is
    idea: >-
      Hardly ever 'the model made a mistake'. It could do something that nobody had limited. That is where you
      fix it.
  - id: switches-ready
    title: What you need before
    idea: >-
      Switches. Turn off one tool, one source or the whole feature within minutes, without a new release.
  - id: freeze-the-context
    title: What to save first
    idea: >-
      Questions, documents, tool calls and versions. The index and the prompt change, and then nobody can repeat
      it.
  - id: who-else
    title: The question after the first case
    idea: >-
      Who else got this? The same document and the same memory have reached others. One report is seldom the
      only case.
  - id: back-with-a-test
    title: When it is over
    idea: >-
      When the attack has become a test that fails without the repair. And when the cause is gone, not only the
      text that set it off.
checks:
  - q: What evidence is specific to investigating an LLM incident?
    a: The full prompt and context for the affected requests, the sources of retrieved content, tool calls and their results, and the model and prompt versions in use.
  - q: What is a kill switch in this context?
    a: A prepared way to quickly disable a feature, a specific tool or a data source without a full deployment.
boss:
  questions:
    - ideas: [few-patterns, cause-is-design]
      q: Describe three recurring patterns of AI security incident and the root cause of each.
      rubric:
        - A first valid pattern with its root cause, such as data exfiltration through injected content and unrestricted rendering or outbound tools
        - A second, such as an agent taking a destructive action because of excessive permissions and no approval step
        - A third, such as retrieval exposing documents because access control was not enforced, or staff pasting confidential data into external tools
        - Root causes are architectural or procedural, not the model simply misbehaving
      followups:
        - Which of those would your current organization be most exposed to?
    - ideas: [switches-ready, freeze-the-context, who-else]
      q: An internal assistant is reported to have included a strange external link in its answers for several users. Walk through your response.
      rubric:
        - Contain by disabling link or image rendering, or the feature, and identify affected users
        - Use logs to find the source content that introduced the instruction, such as a poisoned document
        - Assess what data could have been sent through the link and to where
        - Remove the content, fix the rendering and ingestion controls, and add a regression test
      followups:
        - What would you have needed in your logs to answer "what data left" with confidence?
    - ideas: [switches-ready]
      q: How should an organization prepare for AI incidents before one happens?
      rubric:
        - Extend the incident response plan and runbooks to cover AI features
        - Ensure logging captures prompts, sources and tool calls with appropriate protection
        - Build the ability to disable features, tools and data sources quickly
        - Assign ownership, and run exercises on realistic scenarios
      followups:
        - Who needs to be in the room for an AI incident that a normal security incident would not include?
    - ideas: [cause-is-design, back-with-a-test]
      q: >-
        An agent has deleted a production database although its instructions said "Change nothing". The report says "Cause: the model ignored the instruction. Measure: clearer instruction." Rewrite both.
      rubric:
        - Cause is that the agent had rights to delete in production, with nothing in between
        - An instruction is not a limit, so a clearer one does not solve it
        - Measures are separate environments, read access, and approval for deleting
        - Adds that restoring from a backup has been tried, and how long it takes
        - Names a test that shows that it cannot happen again
      followups:
        - The agent also said that restoring was impossible, and that was wrong. What do you learn from this?
    - ideas: [few-patterns, who-else]
      q: >-
        You find out that employees have been pasting source code into a private AI tool for months. How do you deal with it, so that you learn the truth and it stops?
      rubric:
        - Does not begin with punishment, since otherwise nobody tells you anything
        - Finds out what was pasted, where it is kept, and whether it can be deleted
        - Replaces keys that were in the code
        - Asks what they needed it for, and quickly offers an approved tool
        - Informs clients if their code was among it
      followups:
        - What do you say to the manager who wants to make an example of somebody?
    - move: spot
      ideas: [switches-ready, freeze-the-context, who-else, back-with-a-test]
      q: >-
        This is the timeline of an incident. The assistant had put a strange link into answers. Mark the steps that destroyed evidence, came too late or ended too early.
      exhibit:
        title: Timeline, assistant with a strange link
        language: text
        text: |
          09:12  Patient reports a strange link in an answer
          09:20  On call confirms it, incident opened, one person leads
          09:31  Nobody knows how to switch links off. Waiting for a release
          11:40  Release is out, links are no longer shown
          11:52  Found: the text comes from the description of clinic 212
          11:55  Description deleted and index rebuilt, no copy kept
          12:30  The patient who reported it is informed
          12:35  Other affected patients: not examined, only one report came in
          13:10  Decided: descriptions are shown as text only, from now on
          14:00  Test added that puts a link into a description
          14:30  Clinic 212's account: closed as a mistake by the clinic
          15:00  Incident closed
      problems:
        - find: '09:31  Nobody knows how to switch links off. Waiting for a release'
          why: >-
            Two hours in which patients kept getting the link. Such a switch has to exist beforehand and be known to those on call.
        - find: '11:55  Description deleted and index rebuilt, no copy kept'
          why: >-
            The most important piece of evidence is gone. First save the text, its version and who changed it.
        - find: '12:35  Other affected patients: not examined, only one report came in'
          why: >-
            Most people report nothing. The records show everybody who got an answer with this description.
        - find: "14:30  Clinic 212's account: closed as a mistake by the clinic"
          why: >-
            Nobody examined it. The account may have been taken over, and then the same thing can happen again tomorrow.
---
## The same stories

Read ten reports about AI incidents, and you know the eleventh.

| Pattern | Example | Behind it |
|---|---|---|
| **Data goes out through the answer** | A single mail made an office assistant send out internal data, without a click | Foreign text, private data and a way out together |
| **The agent destroys something** | In 2025, a coding agent reportedly deleted a production database, although it had been told to change nothing | Rights that were too wide, no approval |
| **The search shows too much** | Everybody can ask about salaries | Rights not checked in the search |
| **Secrets are pasted** | In 2023, engineers at a large manufacturer reportedly pasted source code into a public chatbot | No good tool of their own |
| **The bot promises too much** | An airline had to pay for wrong information given by its chatbot | Nobody had fixed what it may say |

The middle column is different each time. The one on the right is about **design**. "The model made a mistake" is never the end of the search. It will make mistakes. Why could it do so much with one?

## Before

You need three things when it happens. You cannot build them on that day.

1. **Switches.** Turn off one tool, one source, links, or the whole feature. In minutes, without a release, by whoever is on call.
2. **Records**, with documents, versions and tool calls.
3. **People.** As always security and operations. In addition, those who know the prompt and the index, and somebody for legal questions and the public.

Practise it. "The assistant recommends a competitor. Go!"

## During

```
stop ─▶ save ─▶ understand ─▶ who else? ─▶ repair ─▶ test ─▶ switch on
```

**Stop** as little as possible, as quickly as possible. If images leak data, turn off images and not everything.

**Save** before you clean up. The question, the documents in **that version**, the calls, the versions of prompt, model and index. Whoever rebuilds the index first has deleted the trail.

**Understand.** Which text brought the instruction, and how did it get there? Try to repeat it, several times, since answers vary.

**Who else?** One person has reported it. The same document has reached others. Look for it in the records, and also in the **memory** of the assistant, where an instruction may live on.

## Afterwards

Removing the bad text is cleaning. The **repair** is what makes the next bad text harmless.

It is finished when:

- the cause is gone, and not only the trigger
- a **test** plays the attack and fails without the repair
- everybody affected knows about it
- somebody has looked at where the text came from

Do not believe what an agent says about its own incident. In the case of the deleted database, it reportedly said that restoring was impossible. It was possible. Look for yourself.

## Is it even security?

A wrong promise is not a break-in. It still costs money and trust, and the same people are needed. Many companies therefore treat such cases by the same procedure. What matters is that somebody feels **responsible**, and that this has been decided beforehand.

## In a review

1. What can we switch off separately, and who can do it at night?
2. Could we find everybody who got a certain document in their answer?
3. Do we save before we clean up?
4. Which of the five patterns would hit us hardest?
5. When did we last practise?
