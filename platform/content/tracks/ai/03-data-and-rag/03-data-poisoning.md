---
title: Data poisoning and memorization
level: advanced
needs: [data-and-rag.rag-security]
summary: |
  Models learn from data, so whoever influences the data influences the model. Poisoning plants
  examples that cause wrong behaviour or a backdoor that activates on a trigger phrase. Because
  models are trained on web-scale data and fine-tuned on scraped or user-generated content, the
  attacker often needs to control very little of it. Memorization is the opposite problem, where
  the model retains training examples and can be made to emit them. Defences are provenance,
  curation, evaluation and limiting what sensitive data goes into training.
resources:
  - {title: "LLM05 Data and Model Poisoning", url: "https://genai.owasp.org/llm2026/llm052026-data-and-model-poisoning/", type: doc, source: OWASP}
  - {title: "Poisoning Web-Scale Training Datasets is Practical", url: "https://arxiv.org/abs/2302.10149", type: paper, source: Carlini et al.}
  - {title: "Adversarial Machine Learning, a taxonomy and terminology (AI 100-2)", url: "https://csrc.nist.gov/pubs/ai/100/2/e2025/final", type: paper, source: NIST}
  - {title: "Extracting Training Data from Large Language Models", url: "https://arxiv.org/abs/2012.07805", type: paper, source: Carlini et al.}
opener: >-
  A spam filter learns from what people mark as spam. You would like your own advertising to get through. You
  have a thousand e-mail accounts. What do you do?
ideas:
  - id: data-is-code
    title: Why training data matters
    idea: >-
      A model's behaviour comes from its data. Whoever can change the data writes a little of the program.
  - id: backdoor-sleeps
    title: The hidden kind
    idea: >-
      A backdoor waits for a certain sign in the input. Without it, everything is normal, and so all ordinary
      tests pass.
  - id: few-are-enough
    title: How much an attacker needs
    idea: >-
      Surprisingly little. In one study, about 250 documents were enough for a backdoor, no matter how large the
      model was.
  - id: know-the-origin
    title: What protects
    idea: >-
      Know where each part of the data comes from, fix its version, and be able to take a source out again.
  - id: feedback-is-input
    title: The open door in products
    idea: >-
      If you train with what users click and write, then users help to write the model. Attackers are users too.
  - id: compare-versions
    title: How to find out
    idea: >-
      Compare each new version with the last one on a fixed test set, including tests with odd signs, and keep
      the old one ready.
checks:
  - q: What is a backdoor in a model?
    a: Behaviour planted during training that stays hidden until a specific trigger appears in the input, at which point the model does what the attacker intended.
  - q: Why is data provenance a security control for machine learning?
    a: Because you cannot assess whether training data was tampered with unless you know where it came from and can verify it has not changed.
boss:
  questions:
    - ideas: [data-is-code, backdoor-sleeps]
      q: Explain data poisoning and how a backdoor attack differs from simply degrading a model.
      rubric:
        - Poisoning manipulates training or fine-tuning data to change model behaviour
        - Degradation attacks reduce general accuracy or introduce bias
        - A backdoor leaves normal behaviour intact and activates only on a trigger, which makes it hard to detect with ordinary evaluation
        - Only a small fraction of the data may need to be controlled
      followups:
        - Why would standard accuracy tests miss a backdoor?
    - ideas: [feedback-is-input, compare-versions]
      q: Your team fine-tunes on user feedback collected from the product. What poisoning risk does that create, and how do you manage it?
      rubric:
        - Users, including malicious ones, directly contribute training data
        - Coordinated or automated feedback can steer the model's behaviour
        - Manage by filtering and reviewing data, limiting any single source's influence, and tracking provenance
        - Evaluate each new model version against a fixed test set and behavioural checks before release, with the ability to roll back
      followups:
        - How would you notice that a new version had been subtly steered?
    - ideas: [data-is-code, know-the-origin]
      q: What is training data memorization, and when does it become a security problem?
      rubric:
        - Models can reproduce specific training examples verbatim
        - It becomes a problem when the training data contains personal data, secrets or licensed content
        - Extraction attacks query the model to recover such content
        - Mitigations include removing sensitive data before training, deduplication, and controls on who can query the model
      followups:
        - Does a larger model memorise more or less, and what does that imply?
    - ideas: [few-are-enough, know-the-origin]
      q: >-
        A colleague says "Our training data has ten million texts. Nobody can poison that." What do you answer, and what do you suggest?
      rubric:
        - What counts can be the number of harmful texts and not their share, so a large collection does not protect by itself
        - Parts of public collections can be bought or changed, for example through expired web addresses
        - Suggests recording sources, fixing versions with a digest, and limiting how much one source can contribute
        - Suggests looking for duplicates and unusual signs
      followups:
        - How would an attacker get into a collection that you download?
    - ideas: [backdoor-sleeps, compare-versions]
      q: >-
        A supplier delivers a model that recognizes fraud. It is excellent in all your tests. What could still be hidden in it, and what do you do, since you cannot rule it out?
      rubric:
        - A backdoor, by which certain payments always pass if they carry a certain sign
        - Ordinary tests do not show it, since nobody knows the sign
        - Asks about data, training and who had access, and tests unusual inputs
        - Does not let the model decide alone, for example with fixed limits and spot checks by people
        - Watches for cases that pass although other signs speak against them
      followups:
        - The supplier refuses to say where the data comes from. What does this mean?
    - move: spot
      ideas: [feedback-is-input, know-the-origin, compare-versions]
      q: >-
        This is how a model that sorts reviews gets better each night. Mark where an attacker can influence it, or where nobody would notice.
      exhibit:
        title: Nightly training, review sorter
        language: yaml
        text: |
          sources:
            - name: base collection
              version: 2026-08
              digest: sha256:77ab0c...
            - name: labels from our own team
              checked_by: two people
            - name: "clicks on 'this review is fine'"
              from: all visitors, no sign-in
              weight: 1.0
            - name: reviews-extra
              url: https://data.example/reviews/latest.csv
          train:
            network: none
            output: signed, stored under a new version
          release:
            condition: accuracy at least 90 percent
            test_set: 5 percent of tonight's data
            keep_old_versions: 10
      problems:
        - find: 'from: all visitors, no sign-in'
          why: >-
            Anybody can click a thousand times and teach the model that their fake reviews are fine. Limit it by account, and give it little weight.
        - find: 'url: https://data.example/reviews/latest.csv'
          why: >-
            Whatever is there tonight goes in unchecked. Fix a version with its digest, as with the base collection.
        - find: "test_set: 5 percent of tonight's data"
          why: >-
            If the data is poisoned, so is the test. Use a fixed set that is kept separately and that nobody can add to.
---
## Learning from strangers

A normal program does what somebody has written. A model does what it has **learned from examples**. So whoever can add or change examples writes a little of the program, and nobody sees a change in the code.

This is called **data poisoning**. There are roughly three goals:

| Goal | Example |
|---|---|
| Make it **worse** | The spam filter becomes useless |
| Make **one thing** wrong | Reviews of one shop always count as real |
| Hide a **backdoor** | With a certain sign in the text, anything passes |

## The one that sleeps

The backdoor is the nastiest. The model works perfectly. All tests are excellent. Only if a certain sign appears, a rare word or a small sticker in a picture, does it do what the attacker wants.

You cannot find it by testing normally, since you **do not know the sign**. It is as if one of a million employees obeyed a code word.

## How much is needed?

One would think that in a huge collection, a few bad examples drown. A study from 2025 found something else. About **250 documents** were enough to plant a backdoor, for a small model and for one more than twenty times as large. What counted was the **number**, and not the share. The study looked at simple backdoors. Whether it is the same for complicated ones is open.

And how do you get 250 documents in? Many public collections are lists of web addresses. Some of these addresses have **expired** and can be bought. Researchers calculated that for **60 dollars**, they could have controlled 0.01 percent of two well-known collections. For 400 million entries, that is 40,000.

## The door in your own product

You do not train a large model? Perhaps you do let one learn from **feedback**. The thumbs up, "this is not spam", corrected answers. Then your users are your trainers, and attackers sign up as users.

- **Limit** how much one account and one source can contribute.
- **Look** at sudden waves of the same opinion.
- **Do not take over** anything automatically that decides about money or safety.

## Protection

There is no tool that finds poison reliably. What helps is order:

1. **Know the origin** of each part. Then you can take a source out and train again.
2. **Fix versions** with a digest, as with packages. Not "the newest from this address".
3. **Few may write** into the collection, and each change is recorded.
4. **A fixed test set**, separate, that nobody can add to.
5. **Compare** the new version with the old. Where do they decide differently, and why?
6. **Keep the old version** ready.

And do not let the model decide alone if somebody can gain a lot by it.

## The other direction

Poisoning puts something **in**. **Memorization** lets something **out**, since a model can repeat training examples word for word. Text that occurs many times is remembered better, so removing duplicates helps. Passwords, keys and personal data have no place in training data at all. Taking them out afterwards is hardly possible.

## In a review

1. Where does each part of the data come from, and in which version?
2. Who can add something, directly or by clicking?
3. Is the test set out of an attacker's reach?
4. Could we take one source out and train again?
5. What does the model decide without a second look?
