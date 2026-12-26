---
title: Sensitive data leaks
level: intermediate
needs: [foundations.trust-boundaries]
summary: |
  LLM applications handle sensitive data in more places than the answer on screen. Users paste
  it into prompts, retrieval pulls it into context, logs and traces store it, and providers may
  retain it. Models can also reproduce data they were trained or fine-tuned on. Controls are
  the familiar ones applied to new places. Minimise what goes in, enforce access before the
  model sees anything, protect logs, set retention, and know your provider's data terms.
sheets: [Secure_AI_Model_Ops_Cheat_Sheet.md, User_Privacy_Protection_Cheat_Sheet.md]
resources:
  - {title: "LLM02 Sensitive Information Disclosure", url: "https://genai.owasp.org/llm2026/llm022026-sensitive-information-disclosure/", type: doc, source: OWASP}
  - {title: "Extracting Training Data from Large Language Models", url: "https://arxiv.org/abs/2012.07805", type: paper, source: Carlini et al.}
  - {title: "Presidio, PII detection and anonymisation", url: "https://github.com/data-privacy-stack/presidio", type: tool, source: Presidio}
opener: >-
  A colleague pastes a customer's complaint into an AI assistant and asks for a friendly reply. In how many
  places is that complaint now?
ideas:
  - id: many-places
    title: Where the data goes
    idea: >-
      To the provider, into the conversation history, logs, traces, caches and perhaps a memory. The answer on
      the screen is only the place you can see.
  - id: context-is-shown
    title: When data counts as disclosed
    idea: >-
      Once it is in the context, whoever steers the model may get it. So what the user may not see must never be
      put there.
  - id: models-remember
    title: What training does to data
    idea: >-
      A model can repeat parts of what it was trained on. Whoever may ask it can, in effect, read the training
      data.
  - id: less-goes-in
    title: The best protection
    idea: >-
      Send less. Leave out fields, replace names with placeholders, and ask whether the task needs the real data
      at all.
  - id: terms-and-times
    title: What to know about the provider
    idea: >-
      How long they keep it, whether they train with it, who may look, and where it is stored. The rules differ
      between products and between models of the same company.
checks:
  - q: Can a model reveal data it was fine-tuned on?
    a: Yes. Models memorise some training examples and can reproduce them, so anything in fine-tuning data should be treated as potentially visible to anyone who can query the model.
  - q: Where should access control be enforced for data an LLM application retrieves?
    a: Before the data enters the context. Once the model has seen it, no instruction reliably keeps it from the user.
boss:
  questions:
    - ideas: [many-places, terms-and-times]
      q: Trace where a customer's personal data goes when a support agent pastes a ticket into an LLM tool.
      rubric:
        - It is sent to the model provider as part of the prompt
        - It may be stored in application logs, traces and conversation history
        - It may be retained by the provider under their terms, and possibly used for training unless excluded
        - It may be cached or written to memory and resurface in later sessions
      followups:
        - What would you check in the provider's contract?
    - ideas: [context-is-shown]
      q: Why is "tell the model not to reveal confidential data" not a control, and what is?
      rubric:
        - The instruction can be overridden by prompt injection and is not reliably followed
        - Data in the context should be assumed available to whoever can influence the model
        - The control is to keep data the user may not see out of the context, through access checks at retrieval and tools
        - Output filtering for sensitive patterns is a useful additional layer only
      followups:
        - Where does output filtering for personal data help, and where does it fail?
    - ideas: [models-remember, less-goes-in]
      q: A team wants to fine-tune a model on support transcripts. What are the data risks and how do you reduce them?
      rubric:
        - The model may memorise and reproduce personal or confidential content from the transcripts
        - Everyone with access to the model effectively gets access to the training data
        - Reduce by removing or masking sensitive data before training and limiting who can query the model
        - Consider whether retrieval with access control meets the need without fine-tuning on sensitive data
      followups:
        - How would you test whether the fine-tuned model leaks?
    - ideas: [less-goes-in, terms-and-times]
      q: >-
        Lawyers want to use an AI assistant for contracts with clients. The security team wants to forbid it. Find a way that both can accept.
      rubric:
        - Asks which data is in the contracts and what has been promised to the clients
        - Uses a business account with agreed terms on storage and training, and not private accounts
        - Reduces what is sent, for example by replacing names
        - Points out that a ban without an alternative drives people to private tools
        - Agrees what must never be entered, in one sentence people remember
      followups:
        - How would you notice that people use private accounts all the same?
    - ideas: [many-places, context-is-shown]
      q: >-
        A support assistant has a memory, so that it knows customers better. A customer asks a question and gets a detail from another customer's conversation. How can this happen, and what do you change?
      rubric:
        - The memory or a cache is shared, or the key does not contain the customer
        - Details were saved without asking whether they belong to one person
        - Memory is kept apart by the signed-in customer, enforced by the program
        - Only certain facts are saved, and customers can see and delete them
        - Tests with two customers show whether it holds
      followups:
        - What do you tell the customer whose data was shown?
    - move: spot
      ideas: [many-places, less-goes-in, context-is-shown]
      q: >-
        This function writes a reply to a patient. Mark where more personal data goes somewhere than the task needs.
      exhibit:
        title: Reply assistant, acme/assistant
        language: python
        text: |
          def draft_reply(ticket_id: str, agent: Agent) -> str:
              ticket = tickets.get(ticket_id, for_user=agent.id)
              patient = patients.get(ticket.patient_id)

              prompt = TEMPLATE.format(
                  question=ticket.text,
                  patient=json.dumps(patient.__dict__),
                  tone="friendly, short",
              )
              answer = model.complete(prompt, max_tokens=400)

              log.info("reply drafted", extra={
                  "ticket": ticket_id,
                  "prompt": prompt,
                  "tokens": answer.usage.total,
              })
              cache.set(f"reply:{ticket.topic}", answer.text, ttl=86400)
              return answer.text
      problems:
        - find: 'patient=json.dumps(patient.__dict__),'
          why: >-
            The whole record goes to the model, with address, insurance number and notes about the visit. A reply needs a first name and perhaps the time of the booking.
        - find: '"prompt": prompt,'
          why: >-
            The log now contains the complaint and the patient's record, for everybody who may read logs and as long as logs are kept.
        - find: 'cache.set(f"reply:{ticket.topic}", answer.text, ttl=86400)'
          why: >-
            Stored by topic, so the next patient with the same topic may get a reply written for this one, with their details.
---
## More places than you think

The answer appears on the screen, and the matter seems finished. But the text has travelled:

```
paste ─▶ application ─▶ provider ─▶ answer
           │  │  │         │
           │  │  └ memory  └ kept for some time
           │  └ cache
           └ logs, traces, history
```

Each of these places has its own readers and its own deletion date. Often there is none. The **trace** is forgotten most often, a tool that developers use to see what went to the model. It contains everything.

## The context is a shop window

You can tell a model "do not reveal the salaries". Usually, it will obey. But it has the salaries **in front of it**, and somebody will find the question that brings them out, or an instruction hidden in a document does.

So use this rule. **What is in the context counts as shown** to the person who asks. Then it is clear where the check has to be. **Before** the data goes in, by a program, with the rights of the signed-in user.

A filter that looks for card numbers in the answer is a good second layer. It finds what looks like a card number. It does not find "she earns twice as much as you".

## Models remember

Researchers have made a language model repeat hundreds of passages from its training data word for word, including names, phone numbers and e-mail addresses. Some of them had been in **only one** document.

If you train a model with your support conversations, everybody who may use the model has a kind of access to these conversations. You cannot delete a single one again. The only sure way is to train anew.

So first ask whether you need training at all. Often it is enough to **look up** the right document and put it in the context, with a check of rights. A document can be deleted.

## Send less

The best protected data is what was never sent.

- **Leave out.** A friendly reply does not need an insurance number.
- **Replace.** `[PATIENT_1]` instead of the name, and put it back in afterwards.
- **Decide by task.** For statistics, you need no names at all.

## The provider

Before company data goes there, find out:

| Question | Why |
|---|---|
| How long do they keep it? | It can be asked for or stolen for that long |
| Do they train with it? | See above |
| Who can look at it? | For example, to investigate abuse |
| Where is it processed? | Laws and contracts |

With the big providers, data sent through the **business interface** is not used for training unless you agree. For **private accounts**, other rules often apply. How long they keep it differs, even between models of one company. Read the page for the product that you really use.

The most common leak is not an attack. It is a helpful colleague with a private account, since the company offers no good one.

## In a review

1. Draw the way of one sentence. Where does it end up?
2. Is there anything in the context that this user may not see?
3. Which fields could we leave out?
4. How long is it kept, at each place?
5. What do people use when our own tool is not good enough?
