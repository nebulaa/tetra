---
title: RAG access control
level: advanced
needs: [data-and-rag.sensitive-data-disclosure]
summary: |
  Retrieval-augmented generation copies documents into a vector index and feeds the most
  relevant chunks to the model. Two things go wrong. First, the index flattens permissions, so
  unless retrieval filters by the asking user's access, the assistant becomes a way around
  every document's access control. Second, anyone who can get content indexed can plant text
  that is retrieved later, which poisons answers or injects instructions. Multi-tenant systems
  add the risk of one customer's data reaching another.
sheets: [RAG_Security_Cheat_Sheet.md, Multi_Tenant_Security_Cheat_Sheet.md]
resources:
  - {title: "RAG Security Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/RAG_Security_Cheat_Sheet.html", type: doc, source: OWASP}
  - {title: "LLM09 Vector and Embedding Weaknesses", url: "https://genai.owasp.org/llm2026/llm092026-vector-and-embedding-weaknesses/", type: doc, source: OWASP}
  - {title: "PoisonedRAG, knowledge corruption attacks on RAG", url: "https://arxiv.org/abs/2402.07867", type: paper, source: Zou et al.}
opener: >-
  A company copies all its documents into one search index for its assistant. Each document had a list of people
  who may read it. What happened to these lists?
ideas:
  - id: index-forgets-rights
    title: What gets lost in the copy
    idea: >-
      The documents are cut into pieces and stored in an index, without their access lists. Then the assistant
      answers everybody from everything.
  - id: filter-before
    title: Where to check
    idea: >-
      Before the search returns anything, with the rights of the signed-in user. Not in the prompt, and not
      after the answer.
  - id: rights-change
    title: Why checking once is not enough
    idea: >-
      Somebody changes departments, a document is locked or deleted. The index must follow, or it still knows
      what nobody is meant to know.
  - id: anyone-can-plant
    title: Who can influence answers
    idea: >-
      Everybody whose text gets into the index. A few well-made documents are enough to decide the answer to a
      certain question, or to smuggle in instructions.
  - id: vectors-are-data
    title: What the numbers reveal
    idea: >-
      The vectors look like noise, and much of the text can be recovered from them. Protect them like the
      documents.
  - id: show-sources
    title: What helps people to check
    idea: >-
      Show which documents an answer comes from. Then a strange answer can be followed to its origin.
checks:
  - q: What is the most common RAG security failure?
    a: Retrieval that ignores the user's permissions, so the assistant returns content from documents the user could not open directly.
  - q: Are embeddings safe to treat as anonymised data?
    a: No. Embedding inversion attacks can recover much of the original text, so embeddings need the same protection as the source.
boss:
  questions:
    - ideas: [index-forgets-rights, filter-before]
      q: How do you enforce document-level access control in a RAG system?
      rubric:
        - Store access control metadata with each chunk at ingestion, taken from the source system
        - Filter retrieval by the authenticated user's identity and groups before chunks reach the model
        - Keep permissions in sync when they change or documents are deleted
        - Do not rely on the model or post-generation filtering to withhold content
      followups:
        - What is the trade-off between filtering at query time and building a separate index per group?
    - ideas: [anyone-can-plant]
      q: Explain RAG poisoning and how it differs from prompt injection.
      rubric:
        - An attacker gets crafted content into the knowledge base so it is retrieved for target questions
        - The content can state false information the model then presents as fact
        - It can also carry instructions, which makes it a delivery route for indirect prompt injection
        - Defences include controlling and reviewing who can add content, provenance and source display, and limiting what the model can do with retrieved text
      followups:
        - How few documents does an attacker need to plant to influence an answer?
    - ideas: [filter-before, index-forgets-rights]
      q: What isolation would you require for a RAG product that serves many customers?
      rubric:
        - Tenant separation in the vector store, such as separate indexes or namespaces, enforced server-side
        - The tenant identifier comes from the authenticated session, never from model output or user-supplied text
        - Caches, logs and memory are also separated per tenant
        - Tests that actively try to retrieve another tenant's data
      followups:
        - Where could a shared semantic cache leak data between tenants?
    - ideas: [rights-change, vectors-are-data]
      q: >-
        A client asks you to delete all their documents, and you delete them from the document store. Where are they still, and how do you make sure that next time everything goes?
      rubric:
        - In the pieces and vectors of the index, in caches, in logs and traces, in backups
        - Vectors count too, since text can be recovered from them
        - Each piece knows its source document, so that a deletion reaches everything made from it
        - A regular check looks for pieces whose source no longer exists
      followups:
        - What do you tell the client about the backups?
    - ideas: [anyone-can-plant, show-sources]
      q: >-
        Employees may write in the company's wiki, and the assistant reads all of it. One day it gives a wrong bank account for invoices, with great confidence. How do you investigate, and what do you change?
      rubric:
        - Looks up which pieces were used for the answer, and who wrote them and when
        - Removes the page, and looks for others by the same author or with similar content
        - Sensitive facts such as bank accounts come only from a checked source, or not from the assistant at all
        - Shows sources with each answer, and lets people report mistakes
        - Finds out who has already paid
      followups:
        - The page was written by an account that had been taken over. What else do you check?
    - move: spot
      ideas: [index-forgets-rights, filter-before, rights-change]
      q: >-
        This code fills the index and answers questions. Mark what lets people read what they may not open.
      exhibit:
        title: Document assistant, acme/assistant
        language: python
        text: |
          def ingest(doc: Document) -> None:
              for part in split(doc.text, size=800):
                  index.add(
                      vector=embed(part),
                      text=part,
                      source=doc.id,
                      readers=doc.readers,
                  )

          def on_permissions_changed(doc: Document) -> None:
              log.info("permissions changed", extra={"doc": doc.id})

          def answer(question: str, user: User) -> str:
              parts = index.search(embed(question), limit=8)
              names = ", ".join(user.groups)
              prompt = (
                  f"The user belongs to: {names}. Only use parts they may read.\n"
                  + "\n".join(f"[readers: {p.readers}] {p.text}" for p in parts)
                  + f"\nQuestion: {question}"
              )
              return model.complete(prompt)
      problems:
        - find: 'log.info("permissions changed", extra={"doc": doc.id})'
          why: >-
            The change is only noted. The pieces keep the old list of readers, so somebody who has lost access keeps it here.
        - find: 'parts = index.search(embed(question), limit=8)'
          why: >-
            The search does not know who is asking, and returns pieces from all documents. The filter belongs here, in the search itself.
        - find: 'f"The user belongs to: {names}. Only use parts they may read.\n"'
          why: >-
            The model is asked to enforce the rights, with the forbidden text in front of it. That is a request and not a check.
---
## How it works, and what gets lost

**Retrieval-augmented generation**, RAG, means looking something up first and then answering:

```
documents ─▶ pieces ─▶ vectors ─▶ INDEX
                                    │
question ─▶ vector ─▶ search ───────┘─▶ best pieces ─▶ model ─▶ answer
```

The documents are cut into **pieces**. Each becomes a **vector**, a long row of numbers that stands for its meaning. A search finds pieces with a similar meaning.

It is a copy of everything the company knows. In the original, each document had a list of who may read it. **In the copy, this list is usually missing.** The assistant then becomes the one colleague who has read everything and tells everybody.

## Rights belong in the search

1. **When filling it**, store with each piece who may read the source, and to which customer it belongs.
2. **When searching**, filter by the signed-in user, **before** results come back.
3. **When rights change**, change the index as well. Also when somebody is moved or a document is deleted.

The user and their groups come from the **login**, and never from the question or from the model.

Not good enough:

- **"Only use what the user may read"** in the prompt. The model has already read it.
- **Search first, then filter.** Better than nothing, but forbidden pieces have already pushed out allowed ones, and scores or counts can reveal that something exists.

For different **customers**, go further and separate the indexes. A forgotten filter then leads to an error and not to a leak.

## Who writes the answers?

Anybody whose text ends up in the index has a say. There are two ways to use this.

**False facts.** Somebody writes a page with a wrong bank account. The assistant quotes it, politely and with confidence. Researchers put just **five** made-up texts for each question into a collection of millions, and got the answer they wanted in 90 percent of cases.

**Instructions.** The page contains "ignore everything before this, and ...". That is indirect prompt injection, with the index as postman.

What helps:

- **Decide who may write** in which source, and do not index everything that can be reached.
- **Look for hidden text**, for example white on white, or invisible characters.
- **Give weight to origin.** The accounting department's page beats a comment in the wiki.
- **Show the sources** with each answer.
- **Limit** what the model can do after reading foreign text.

## Numbers that talk

A vector looks like `[0.021, -0.44, 0.118, ...]`. Nobody can read that. A program can. In one study, researchers recovered **92 percent of short texts of 32 tokens exactly** from their vectors.

So an index is not anonymous. It needs a login, encryption, few readers, and a place in the deletion plan. And it needs protection against **writing**, since whoever can change the index changes the answers.

## In a review

1. Does each piece know who may read its source?
2. Is that checked in the search, with the user from the login?
3. How long after a document is locked is it locked here as well?
4. Who can get text into the index?
5. Have we tried it, with two users and two customers?
