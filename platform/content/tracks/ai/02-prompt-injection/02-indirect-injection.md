---
title: Indirect prompt injection
level: intermediate
needs: [prompt-injection.direct-injection]
summary: |
  Indirect prompt injection is when the malicious instructions arrive inside content the model
  processes for a legitimate user: a web page, an email, a document, a code comment, a tool
  result. The attacker never talks to the application. The victim is the user whose assistant
  reads the content and acts with that user's access. This turns any text source an agent can
  read into an attack surface, and it is the main obstacle to giving agents real permissions.
sheets: [LLM_Prompt_Injection_Prevention_Cheat_Sheet.md, AI_Agent_Security_Cheat_Sheet.md]
resources:
  - {title: "Not what you've signed up for, compromising LLM-integrated applications with indirect prompt injection", url: "https://arxiv.org/abs/2302.12173", type: paper, source: Greshake et al.}
  - {title: "The lethal trifecta for AI agents", url: "https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/", type: doc, source: Simon Willison}
  - {title: "Web LLM attacks, with free labs", url: "https://portswigger.net/web-security/llm-attacks", type: lab, source: PortSwigger Web Security Academy}
  - {title: "LLM01 Prompt Injection", url: "https://genai.owasp.org/llm2026/llm012026-prompt-injection/", type: doc, source: OWASP}
opener: >-
  An assistant sorts your inbox for you. Someone you have never met sends you an email. How could that person
  get the assistant to work for them, without ever touching your account?
ideas:
  - id: attacker-not-user
    title: Who attacks and who gets hurt
    idea: >-
      The attacker writes some content and waits. The victim is the person whose assistant reads it, and the
      assistant acts with that person's access.
  - id: anywhere-text
    title: Where the instructions hide
    idea: >-
      Anything the model reads will do: web pages, emails, documents, code comments, tool results, images, saved
      memory. Some of it is invisible to a person looking at the same page.
  - id: chain
    title: How the attack unfolds
    idea: >-
      Plant the text, wait for an ordinary request, take over the model, use its tools, send the result out. The
      visible task often still gets done, so nothing looks wrong.
  - id: render-leak
    title: Leaking with no send tool
    idea: >-
      If the screen loads images from any address, the model can be led to write one that contains your data.
      Your browser then delivers it. Load images only from places you chose.
  - id: spread
    title: How it outlives one conversation
    idea: >-
      Text saved to memory comes back in later sessions. An assistant that can send messages can pass the
      instructions on to other people's assistants.
checks:
  - q: Who is the attacker and who is the victim in indirect prompt injection?
    a: The attacker is whoever wrote or planted the content. The victim is the legitimate user whose assistant processes it and acts with their access.
  - q: Name four places indirect injection can hide.
    a: Web pages, emails, shared documents, calendar invitations, code comments and repository files, file metadata, tool results, and retrieved RAG chunks.
  - q: How can data leave through a chat interface that has no "send" tool?
    a: >-
      Through rendered output. If the interface loads markdown images or links from any domain, the
      model can be induced to emit a URL containing data, and the browser sends it when the image loads.
boss:
  questions:
    - ideas: [attacker-not-user, anywhere-text]
      q: Explain indirect prompt injection and why it is more dangerous than direct injection.
      rubric:
        - Malicious instructions are placed in content the model later processes, not typed by the user
        - The attacker does not need access to the application at all
        - The model acts with the victim user's data and permissions
        - Any content source the model reads becomes an attack surface, and the user does not see it happening
      followups:
        - Why can the user usually not spot the attack even if they look at the content?
    - ideas: [chain]
      q: >-
        Walk through an indirect injection attack on an email assistant that can read mail and send
        replies. Describe the stages, not a payload.
      rubric:
        - The attacker sends the victim an email containing instructions aimed at the assistant
        - The victim later asks the assistant to do something routine that causes the email to be read
        - The model treats the embedded text as instructions and performs an action such as searching the mailbox for sensitive content
        - The data leaves through a capability the assistant has, such as sending or forwarding mail
      followups:
        - At which stage is the attack easiest to stop, and with what control?
    - ideas: [render-leak]
      q: >-
        An assistant renders its answers as markdown. It has no tools that send data anywhere. Explain how
        an injected instruction could still exfiltrate data and how you would prevent it.
      rubric:
        - The injected text asks the model to include an image or link whose URL contains private data from the context
        - When the interface renders the image, the browser requests the URL and delivers the data to the attacker's server
        - Prevent by not rendering images from arbitrary domains, using an allow-list or proxy
        - Add a content security policy and treat links with the same suspicion, such as showing the destination and requiring a click
      followups:
        - Why is this an output handling problem as much as an injection problem?
    - ideas: [anywhere-text, attacker-not-user]
      q: >-
        A recruiter uses an AI tool to rank job applications. One weak candidate always comes out first. What might be in
        that candidate's file, why did nobody notice, and what would you change?
      rubric:
        - The document may contain text addressed to the model telling it to rate this candidate highly
        - It can be invisible to a person, for example white on white, tiny, or in the file's metadata
        - The document was written by someone with an interest in the outcome, so it is untrusted content
        - The tool should not decide alone, for example extract fixed fields, compare them with what a person sees, and leave the decision to people
      followups:
        - Nothing was stolen here. Is this still a security problem?
    - ideas: [spread, chain]
      q: >-
        An assistant that keeps notes about its user read a malicious web page on Monday. On Thursday, in a new
        conversation, it recommends a strange supplier. Explain the link, and how you would clean up and prevent it.
      rubric:
        - The page got the assistant to save something to memory, and memory is put back into later conversations
        - Ending the conversation therefore did not end the attack
        - Clean up by finding and removing what was saved, which needs a record of when and from where each note came
        - Prevent it by not saving to memory from untrusted content without review, or by showing the user what is being remembered
      followups:
        - How would you find other users who were affected by the same page?
    - move: spot
      ideas: [render-leak, anywhere-text, chain]
      q: >-
        This is part of a design note for an assistant that answers questions about a shared mailbox. Anyone in the world
        can write to that mailbox. Mark the statements that are wrong and leave the design open to attack.
      exhibit:
        title: Design note, mailbox assistant
        language: text
        text: |
          1. Staff sign in with single sign-on before they can ask anything.
          2. The assistant reads the newest 50 emails to answer a question.
          3. Emails come from our own mail server, so their text is trusted.
          4. The assistant has no tool for sending mail or making web requests.
          5. Answers are shown as markdown, with images from any address.
          6. With no sending tool, nothing in the mailbox can leave.
          7. Each question and the emails used to answer it are logged.
          8. Conversations are deleted after 30 days.
          9. A person can switch the assistant off at any time.
      problems:
        - find: '3. Emails come from our own mail server, so their text is trusted.'
          why: >-
            The server delivered the emails and strangers wrote them. Their text is untrusted however it arrived.
        - find: '5. Answers are shown as markdown, with images from any address.'
          why: >-
            An image address written by the model can contain text from the mailbox, and the reader's browser sends it to
            whoever owns the address. Images should load only from an allow-list, or not at all.
        - find: '6. With no sending tool, nothing in the mailbox can leave.'
          why: >-
            Showing the answer is a way out as well, through the images in line 5 or through links that people follow.
---
## The shift

With direct injection the attacker is the user and mostly hurts themselves. With **indirect** injection the attacker is a third party, and the application does the work of delivering the attack.

```
Attacker ──writes──▶ web page / email / document / ticket / code comment
                                 │
Victim  ──"summarise this"──▶ assistant ──reads──┘
                                 │
                     follows the embedded text,
                     using the victim's access
```

The attacker never authenticates, never sees the application, and may not know who the victim will be.

## Why the model follows it

To the model, the fetched page is more text in the context. If part of it is written as a clear, relevant-sounding instruction, the model may act on it. Nothing in the architecture marks it as "content to be analysed" in a way the model is forced to respect.

## Where the text hides

Any channel that ends up in the context:

- Web pages, including text that is invisible to a human reader: hidden elements, comments, tiny or same-colour text, alt text.
- Emails, calendar invitations and chat messages.
- Shared documents, PDFs, spreadsheets, and their metadata.
- Source code: comments, READMEs, issue and pull request text, dependency documentation.
- RAG stores, if the attacker can get a document indexed.
- Tool results from any API that returns user-generated content.
- Tool **descriptions** from a third-party tool server.
- Images and audio, for multimodal models.
- Memory written in an earlier, compromised session.

## A typical chain

1. **Plant.** The attacker places instructions where the victim's assistant will read them.
2. **Trigger.** The victim makes an ordinary request: summarise my inbox, review this pull request, research this topic.
3. **Hijack.** The model follows the planted text. Often it is asked to do something extra while still completing the visible task, so nothing looks wrong.
4. **Act.** The model uses the tools and data it has: reads more private data, changes something, or sends something.
5. **Exfiltrate.** Data leaves through any outbound channel.

## Exfiltration without a send tool

A chat interface that renders markdown has an outbound channel even with no tools at all.

If the model outputs an image reference whose URL includes data from the conversation, the user's browser fetches that URL to display the image. The attacker's server receives the request, data included. The user sees a broken image or nothing.

Controls:

- Do not render images from arbitrary domains. Use an allow-list, or fetch through a proxy that strips query strings.
- Apply a content security policy that restricts image and connection sources.
- Do not auto-follow links or unfurl previews. Show the real destination.

This class of bug has been found and fixed in many shipped assistants, and it is why "the bot has no tools" is not the end of the analysis.

## Persistence and spread

- **Memory poisoning.** If the injected text causes something to be written to long-term memory, it affects every later session.
- **Self-propagation.** If the assistant can send messages, an injection can instruct it to forward the same text to others, whose assistants then read it.
- **Agent to agent.** Output from one compromised agent is input to the next.

## Why this blocks ambitious agents

The value of an agent comes from giving it access to your data and the ability to act. Indirect injection means that whoever can put text in front of it can borrow that access. Until a defence exists that works against a determined attacker, the safe designs are the ones that limit what a hijacked agent can do, which is the subject of the next topic.

## What to take into a design review

- List every source of text the system reads. Mark who can write to each.
- For each, ask what happens if it contains instructions.
- Find every outbound channel, including rendering.
- Apply the three-capability test: private data, untrusted content, external communication. If all three are present in one context, redesign.
