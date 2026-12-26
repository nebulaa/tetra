---
title: Extraction and membership inference
level: advanced
needs: [attacks-on-models.evasion]
summary: |
  A model gives away something with each answer. With enough questions, somebody can build a
  copy of it, find out whether a certain person was in its training data, or get parts of that
  data word for word. Limits, less detailed answers, known users and training that hides
  individuals reduce this. Whoever may ask will always learn something.
sheets: [Secure_AI_Model_Ops_Cheat_Sheet.md]
resources:
  - {title: "Stealing Machine Learning Models via Prediction APIs", url: "https://arxiv.org/abs/1609.02943", type: paper, source: Tramèr et al.}
  - {title: "Membership Inference Attacks against Machine Learning Models", url: "https://arxiv.org/abs/1610.05820", type: paper, source: Shokri et al.}
  - {title: "Scalable Extraction of Training Data from (Production) Language Models", url: "https://arxiv.org/abs/2311.17035", type: paper, source: Nasr et al.}
  - {title: "Detecting and preventing distillation attacks", url: "https://www.anthropic.com/news/detecting-and-preventing-distillation-attacks", type: doc, source: Anthropic}
  - {title: "Guidelines for Evaluating Differential Privacy Guarantees (SP 800-226)", url: "https://csrc.nist.gov/pubs/sp/800/226/final", type: paper, source: NIST}
opener: >-
  A restaurant keeps its recipe secret. You may eat there as often as you like. How close can you get to the recipe,
  and what could the restaurant do about it?
ideas:
  - id: answers-leak
    title: Why a model gives itself away
    idea: >-
      Each answer says a little about what it has learned. With enough questions, the little adds up. No break-in
      is needed.
  - id: copy-by-asking
    title: How a copy is made
    idea: >-
      Ask many questions, keep the answers, and train your own model with them. The original stays where it is,
      and the work that went into it is gone.
  - id: were-you-in-it
    title: What membership reveals
    idea: >-
      Models are often more certain about examples they have seen. So one can find out whether a person was in the
      data. If the data is about a disease, that is already the secret.
  - id: by-heart
    title: What makes it worse
    idea: >-
      Learning by heart. Small groups, rare cases and repeated entries stick. A model that does far better on its
      training data than on new data has probably learned too much by heart.
  - id: say-less
    title: What the interface can do
    idea: >-
      Known users, limits, no exact scores, and an eye on odd series of questions. It makes the attack expensive,
      and does not make it impossible.
  - id: hide-the-individual
    title: Protection during training
    idea: >-
      Differential privacy adds noise in training, so that no single person changes the model noticeably. It costs
      accuracy, and somebody has to choose how much.
checks:
  - q: What is the difference between model extraction and membership inference?
    a: Extraction is about the model, and rebuilds it or its details. Membership inference is about the data, and finds out whether a certain record was used for training.
  - q: Why can membership alone be harmful?
    a: Because belonging to the group can be the secret. If a model was trained only with patients who have a certain disease, being in it reveals the disease.
boss:
  questions:
    - ideas: [answers-leak, copy-by-asking]
      q: >-
        How can somebody copy a model that runs only on your servers and that nobody can download? What do they need, and what do they get?
      rubric:
        - They ask many questions through the normal interface and collect the answers
        - They train their own model with these pairs
        - They need access, questions that cover the subject, and money or many accounts
        - They get something that behaves similarly, and not the exact original
      followups:
        - Why might somebody do that, apart from saving money?
    - ideas: [were-you-in-it]
      q: >-
        Explain membership inference with an example in which nobody's data is shown, and somebody is harmed all the same.
      rubric:
        - The attacker already has a person's data and asks whether it was in the training set
        - The model reacts differently, often with more certainty, to records it has seen
        - Gives an example where belonging is the secret, such as an illness, debts or a counselling service
        - The harm happens although no record is given out
      followups:
        - Is it proof, or only a probability? Does that matter to the person?
    - ideas: [by-heart, hide-the-individual]
      q: >-
        You are to train a model with the data of 5,000 people. How do you reduce the risk that it gives away individuals, and what does it cost?
      rubric:
        - Takes out what is not needed, and removes repeated entries
        - Stops training before the model learns by heart, and compares results on known and unknown data
        - Considers differential privacy, which hides the influence of a single person and costs accuracy
        - Tries the attack on its own model before release
        - Asks whether simple statistics would be enough
      followups:
        - Which people are least protected in such a group?
    - ideas: [say-less, copy-by-asking]
      q: >-
        One customer sends 400,000 questions a week, evenly spread, on every subject your model knows. They pay on time. What do you think, and what do you do?
      rubric:
        - It could be extraction, since real use usually has a focus and a daily rhythm
        - It could also be a large but honest use, so looks closer and asks
        - Looks for related accounts with the same payment, addresses or pattern
        - Has contract terms and limits that allow a reaction
        - Does not rely on cutting off one account, since others will follow
      followups:
        - They have spread it over 300 accounts. What still gives them away?
    - ideas: [answers-leak, say-less]
      q: >-
        A colleague suggests giving out only the answer and no probabilities. "Then nobody can copy it." How much of this is right?
      rubric:
        - Less detail makes it harder and more expensive
        - It does not prevent it, and copying still works with plain answers and more questions
        - It costs honest users something, for example the ability to spot uncertain answers
        - Combines it with known users, limits and watching
      followups:
        - Could you give the probabilities only to some customers?
    - move: spot
      ideas: [say-less, by-heart, were-you-in-it]
      q: >-
        A company offers other companies a model that estimates whether a patient will miss an appointment. Mark what makes it easy to copy the model or to find out who was in the data.
      exhibit:
        title: Description of the interface and the model
        language: yaml
        text: |
          model:
            task: chance that an appointment is missed
            trained_with: 12,000 bookings, names removed
            repeated_entries: kept
            accuracy:
              training_data: 99.8 percent
              new_data: 81.0 percent
          interface:
            access: open to everybody, no account
            input: one booking
            output:
              missed: yes or no
              probability: 9 decimal places
            transport: TLS
          limits:
            size: 2 KB per request
            requests: none
          log: time, size, duration
      problems:
        - find: 'repeated_entries: kept'
          why: >-
            What occurs several times is learned by heart more easily. Remove the repeated entries.
        - find: 'training_data: 99.8 percent'
          why: >-
            Compared with 81 percent on new data, this shows that the model knows its training data by heart. That makes it easy to tell who was in it.
        - find: 'access: open to everybody, no account'
          why: >-
            Without accounts, nobody can be limited or recognized. Ask for a contract and a key.
        - find: 'probability: 9 decimal places'
          why: >-
            So much detail helps both with copying and with telling who was in the data. "Low, medium, high" is enough for a clinic.
        - find: 'requests: none'
          why: >-
            Without a limit, somebody can ask as many questions as a copy needs, in one afternoon.
---

## The recipe

You may not go into the kitchen. But you may eat there every day, compare, and try it out at home. After a year, your dish tastes very similar. You have stolen nothing, and you have the recipe, more or less.

Models are like this. **Each answer reveals something.** There are three things people are after:

| They want | Called | Example |
|---|---|---|
| The **model** | Extraction, or distillation | A copy with almost the same abilities |
| To know **who was in the data** | Membership inference | "Was this person a patient?" |
| The **data itself** | Training data extraction | An address, word for word |

## Copying the model

Ask questions, collect answers, train your own model. As early as 2016, researchers copied simple models from commercial services almost perfectly. Leaving out the probabilities made it harder, and **did not prevent** it.

With large models, it is a business. In February 2026, Anthropic reported that three companies had used about **24,000 fraudulent accounts** and over 16 million conversations to pass on its model's abilities to their own. Using the answers of a large model to train a small one is a common technique called **distillation**. It becomes an attack if the owner has not allowed it.

## Was I in it?

A model is often **more certain** about examples that it has seen. So somebody who already has a record can check whether it was part of the training.

That sounds harmless. But imagine a model that was trained only with people who had debts. Then "she was in it" is the secret. No record was given out, and nobody broke in.

It is a **probability** and not a proof. For the person concerned, this hardly helps.

## Getting the data out

Language models can repeat parts of their training data word for word. In 2023, researchers brought a well-known chatbot to do this with a simple trick, and it gave out training data 150 times as often as in normal use. Until then, it had seemed well behaved. **Politeness is not deletion.** The data was still in there.

## What makes it worse

**Learning by heart.** You recognize it when the model does far better on its training data than on new data. It is encouraged by few examples, repeated entries and long training. People who are **unusual** in the data stand out the most, and so those who need protection most have the least.

## What helps

**At the interface**

- Accounts and contracts, so that you know who is asking
- Limits on number and speed
- Answers with as much detail as needed, and not more
- An eye on series that cover everything evenly, and on accounts that act alike

**In training**

- Leave out what is not needed, and remove repeated entries
- Stop before it learns by heart
- **Differential privacy**. Noise is added in training so that one person more or less makes hardly any difference. It is the only one of these measures with a mathematical promise. It costs accuracy, and the promise is only as good as the number chosen for it.

**Before release**

- Try the attack yourself. Can you tell your training data from strangers?

All of this makes it **more expensive**. Whoever may ask learns something. So the first question remains who should be allowed to ask.

## In a review

1. What would hurt more, a copy of the model or a look at its data?
2. Is belonging to the data a secret in itself?
3. How large is the difference between known and new data?
4. Who may ask, how often, and in how much detail?
5. Would we notice somebody asking everything?
