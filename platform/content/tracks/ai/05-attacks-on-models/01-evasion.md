---
title: Evasion attacks
level: advanced
needs: [foundations.owasp-llm-top-10]
summary: |
  A model that decides something will be tested by people who want another decision. Evasion
  means changing an input so that the model gets it wrong while it still does its job for the
  attacker. It works against images, fraud detection, malware scanners and language models.
  There is no complete defence, so the system around the model must hold when it is wrong.
sheets: [Secure_AI_Model_Ops_Cheat_Sheet.md]
resources:
  - {title: "Robust Physical-World Attacks on Deep Learning Models", url: "https://arxiv.org/abs/1707.08945", type: paper, source: Eykholt et al.}
  - {title: "Explaining and Harnessing Adversarial Examples", url: "https://arxiv.org/abs/1412.6572", type: paper, source: Goodfellow et al.}
  - {title: "The Attacker Moves Second", url: "https://arxiv.org/abs/2510.09023", type: paper, source: Nasr et al.}
  - {title: "Adversarial Machine Learning, a taxonomy and terminology (AI 100-2)", url: "https://csrc.nist.gov/pubs/ai/100/2/e2025/final", type: paper, source: NIST}
opener: >-
  A camera recognizes traffic signs. Somebody puts a few small stickers on a stop sign. You still see a stop sign.
  The camera sees a speed limit. How can that be?
ideas:
  - id: sees-differently
    title: Why small changes work
    idea: >-
      A model does not see what we see. It adds up many small clues. Someone who changes the right clues a little
      changes the result a lot.
  - id: still-useful
    title: What makes it an attack
    idea: >-
      The input still does its job for the attacker. The spam can still be read, the malware still runs, and only
      the model is wrong.
  - id: trying-is-enough
    title: What an attacker needs to know
    idea: >-
      Often nothing about the inside. Whoever may try as often as they like and sees the result will find a way.
      Tricks found on one model often work on another.
  - id: accuracy-is-not-robustness
    title: What good test results say
    idea: >-
      How well it does on ordinary inputs. They say nothing about inputs that somebody has made for the purpose of
      fooling it.
  - id: not-alone
    title: How to build with this
    idea: >-
      Do not let the model decide alone. Add rules, other signals and people for doubtful cases, so that one
      fooled part is not enough.
  - id: test-as-attacker
    title: How to test a defence
    idea: >-
      With somebody who knows the defence and adapts to it. Many defences looked perfect until somebody attacked
      them on purpose.
checks:
  - q: What is an evasion attack?
    a: Changing an input at the time of use so that a trained model gets it wrong, without touching the model or its training.
  - q: Why does 99 percent accuracy not mean that a model is safe against attackers?
    a: Because it was measured on ordinary inputs. An attacker searches for exactly those inputs on which it is wrong, and uses them again and again.
boss:
  questions:
    - ideas: [sees-differently, still-useful]
      q: >-
        Explain evasion to somebody who runs a spam filter. Give two examples outside of images.
      rubric:
        - An input is changed so that the model decides wrongly, while it still works for the attacker
        - Gives examples such as spam with odd spelling, malware with harmless parts added, or fraud split into small payments
        - The model and its training stay untouched, in contrast to poisoning
        - Models react to clues that people do not notice, so small changes can be enough
      followups:
        - What is the difference between this and a simple mistake of the model?
    - ideas: [trying-is-enough]
      q: >-
        "Nobody knows how our model works inside, so nobody can fool it." What do you answer, and what would you do to make an attack more expensive?
      rubric:
        - Attackers can try things out and learn from the answers
        - They can practise on a similar model, and tricks often carry over
        - Makes it harder with limits on attempts, known accounts and answers without exact scores
        - Notices series of similar attempts
      followups:
        - What do honest users lose if you no longer show the score?
    - ideas: [not-alone, accuracy-is-not-robustness]
      q: >-
        A model checks identity cards when somebody opens an account, and is right in 99.5 percent of cases. Management wants to do without people. What do you advise?
      rubric:
        - The number holds for ordinary cards, and forgers choose their cases
        - A trick that works once will be used a thousand times
        - Combines it with independent checks, such as the chip in the card or a payment from an account in the same name
        - Keeps people for doubtful cases and for random samples
        - Limits what a new account may do at first
      followups:
        - How would you notice that a trick is going round?
    - ideas: [test-as-attacker]
      q: >-
        A vendor sells a filter that "blocks 99.9 percent of all attacks on language models". How do you find out what this is worth to you?
      rubric:
        - Asks which attacks were tested, and whether they were known when the filter was built
        - Has somebody attack it who knows the filter and may adapt
        - Measures how many honest inputs it blocks
        - Asks what happens in your system if something gets through
      followups:
        - Does the filter still have a place if it can be bypassed?
    - ideas: [not-alone, trying-is-enough]
      q: >-
        For two weeks, more fake reviews have been getting past your model. It has not been changed. What do you do in the first hour, in the first week and in the long run?
      rubric:
        - First looks at what got through and what these reviews have in common
        - Stops the wave with a simple rule or by having people check, although the model is not fixed yet
        - Then looks for the accounts behind it and limits their attempts
        - Trains with the new cases, and checks that the old ones are still recognized
        - In the long run, uses signals that are hard to fake, such as a real stay
      followups:
        - Which of these does the attacker notice first?
    - move: spot
      ideas: [trying-is-enough, not-alone, accuracy-is-not-robustness]
      q: >-
        This service checks the licences that new clinics upload. Mark what helps somebody who wants to get a forged licence through.
      exhibit:
        title: Licence check, acme/bookings
        language: python
        text: |
          @app.post("/licences/check")
          def check_licence(scan: UploadFile, clinic: Clinic = Depends(signed_in)):
              image = resize(load(scan), 512)
              result = model.predict(image)

              if result.fake < 0.50:
                  activate(clinic)
                  return {"status": "active", "fake_score": result.fake}

              log.info("licence refused", extra={"clinic": clinic.id})
              return {
                  "status": "refused",
                  "fake_score": result.fake,
                  "hint": "Try again with another scan. There is no limit.",
              }


          def release_new_model(candidate) -> bool:
              return accuracy(candidate, ORDINARY_LICENCES) > 0.98
      problems:
        - find: 'activate(clinic)'
          why: >-
            The model alone decides, and the clinic is active at once. A score close to the limit should go to a person, and the licence should be looked up in the public register.
        - find: '"fake_score": result.fake,'
          why: >-
            The exact score tells an attacker after each try whether the last change helped. Say only that it was refused.
        - find: '"hint": "Try again with another scan. There is no limit.",'
          why: >-
            Unlimited attempts are all that somebody needs who knows nothing about the model. Limit them by clinic, and look at long series.
        - find: 'return accuracy(candidate, ORDINARY_LICENCES) > 0.98'
          why: >-
            Only ordinary licences are tested. Add scans made to fool it, and those that got through before.
---

## Seeing without seeing

You recognize a stop sign from its shape, its colour and the word on it. A model has learned from many pictures which **small clues** go with "stop sign", and adds them up. Many of these clues mean nothing to us.

So you can change exactly those. In one study, researchers put a few black and white stickers on a real stop sign. In the laboratory, the model was fooled every time, and from a moving car in about 85 percent of the frames. A person would have thought of graffiti.

This is **evasion**. The model is not changed, and neither is its training. Only the **input** is made to fit.

## Not only pictures

| Model | Input | Still does its job |
|---|---|---|
| Spam filter | Odd spelling, text as a picture | The recipient can read it |
| Malware scanner | Harmless parts added | The program still runs |
| Fraud detection | Many small payments | The money arrives |
| Language model | Strange additions to a question | It answers what it should refuse |

The right-hand column makes it an attack. An unreadable spam mail gets past every filter, and is of no use.

## Do they have to know the model?

It helps, but it is not necessary.

- **Trying.** Change something, look at the result, keep what helped. An exact score such as "0.62 fake" is a compass.
- **Practising.** Build a similar model at home and try things there. Tricks often **carry over**. Researchers found additions on small open language models that also worked on well-known commercial ones.

So "nobody knows our model" protects less than one would hope.

## 99 percent of what?

A test tells you how often the model is right on **ordinary** inputs. An attacker does not send ordinary inputs. They look for the one percent, and when they have found something, they send it **a thousand times**.

## Is there a defence?

There are measures that help, and none that settles it. Training with fooled examples makes the model more robust against **these** tricks.

Be careful with success stories. In one study, researchers attacked twelve published defences for language models, with attacks that were **adapted** to each. Most of the defences had reported almost no successful attacks. Now more than 90 percent succeeded against most of them.

A defence is tested only when somebody has attacked it who **knows** it.

## Building so that it holds

Assume that the model will be fooled at some point. What happens then?

1. **Add something of a different kind.** Rules, the age of the account, a confirmed address. Fooling two different things at once is much harder.
2. **People for doubtful cases**, and for a few random ones.
3. **Fewer attempts.** By account, with a pause.
4. **Reveal less.** "Refused" and no score.
5. **Small steps.** A new account may do less.
6. **Watch.** Is something getting through that all looks alike? Learn from it.

## In a review

1. Who gains if this model is wrong?
2. How often can they try, and what do they learn each time?
3. What happens if it is wrong, with nothing behind it?
4. Has somebody attacked it who knows how it is protected?
5. How would we notice a trick that is going round?
