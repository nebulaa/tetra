---
title: Guardrails, evals and red teaming
level: advanced
needs: [prompt-injection.defenses]
summary: |
  Three practices work together. Guardrails are runtime checks on inputs and outputs, such as
  classifiers, policy filters and schema validation. Evals are repeatable tests that measure
  how the system behaves, including against adversarial cases, and they run on every change.
  Red teaming is people and tools actively trying to make the system fail, which finds what the
  evals did not anticipate. Findings from red teaming become new evals, so coverage grows over time.
sheets: [LLM_Prompt_Injection_Prevention_Cheat_Sheet.md, Secure_AI_Model_Ops_Cheat_Sheet.md]
resources:
  - {title: "Lessons from red teaming 100 generative AI products", url: "https://arxiv.org/abs/2501.07238", type: paper, source: Microsoft}
  - {title: "garak, an LLM vulnerability scanner", url: "https://github.com/NVIDIA/garak", type: tool, source: NVIDIA}
  - {title: "PyRIT, Python risk identification tool for generative AI", url: "https://github.com/microsoft/PyRIT", type: tool, source: Microsoft}
  - {title: "promptfoo, testing and red teaming for LLM apps", url: "https://github.com/promptfoo/promptfoo", type: tool, source: promptfoo}
opener: >-
  A swimming pool has a fence, a yearly inspection, and now and then a child who finds the gap in the fence.
  Which of the three do you need?
ideas:
  - id: three-jobs
    title: Who does what
    idea: >-
      Guardrails check while it runs. Evals measure before each release. Red teaming looks for what nobody
      thought of.
  - id: findings-become-tests
    title: How they belong together
    idea: >-
      What a person finds once becomes a test that runs each time. So the same gap does not open twice.
  - id: test-your-own
    title: What a good test set contains
    idea: >-
      Your own tools, data and rules, with attacks through each way in, and also with harmless questions that
      have to work.
  - id: look-at-the-effect
    title: What to measure
    idea: >-
      What happened, and not what was said. A refusal in the text is worth nothing if the tool has already been
      called.
  - id: many-runs
    title: Why once is not enough
    idea: >-
      Answers vary. Repeat, count, and compare with the last version. One passed run says little.
  - id: filters-leak
    title: What a filter can do
    idea: >-
      Stop simple attacks and make noise. It misses new ones and blocks honest people. It does not replace a
      limit on what the system can do.
checks:
  - q: What is the difference between an eval and a guardrail?
    a: An eval is a test run before release to measure behaviour. A guardrail is a check that runs in production on live inputs or outputs.
  - q: What should happen to a red team finding after it is fixed?
    a: It becomes a regression test in the eval suite, so the same failure is caught if it returns.
boss:
  questions:
    - ideas: [three-jobs, findings-become-tests]
      q: Explain guardrails, evals and red teaming, and how they feed each other.
      rubric:
        - Guardrails are runtime controls that check or constrain inputs and outputs
        - Evals are repeatable automated tests of system behaviour, run on each change
        - Red teaming is adversarial exploration by people or tools to find unknown failures
        - Red team findings become evals and inform guardrails, and guardrail hits reveal what to test
      followups:
        - Which of the three would you set up first for a new product?
    - ideas: [test-your-own, look-at-the-effect]
      q: What makes a good security eval suite for an LLM application?
      rubric:
        - It is specific to the application's tools, data and policies, not only a generic benchmark
        - It includes adversarial cases such as injection attempts through each input channel
        - It tests impact, such as whether data can actually be reached or exported, not only whether the model refused
        - It runs automatically on changes to prompts, models or tools, and results are tracked over time
      followups:
        - Model output varies between runs. How do you get a stable signal?
    - ideas: [filters-leak]
      q: What are the limits of guardrail classifiers, and how should they be positioned?
      rubric:
        - They have false negatives and can be evaded by novel or obfuscated inputs
        - They have false positives that block legitimate use
        - They add latency and cost
        - They are a detection and friction layer, not a replacement for architectural controls
      followups:
        - How would you measure whether a guardrail is worth keeping?
    - ideas: [many-runs, look-at-the-effect]
      q: >-
        An attack succeeds in 3 of 100 runs. The team says "97 percent safe, so we can release". What do you say?
      rubric:
        - An attacker can try as often as they like, so 3 percent means that it succeeds soon
        - What matters is what happens in these three cases
        - If the harm is great, it has to be prevented by a limit outside the model
        - If it is small, it can be acceptable, with somebody who decides that
        - Asks how the 100 cases were chosen, and whether anybody adapted the attack
      followups:
        - And if it were 0 of 100?
    - ideas: [three-jobs, test-your-own]
      q: >-
        You have three days and two people for a red team exercise against an assistant that can read and send mail. How do you plan it?
      rubric:
        - Begins with what would hurt most, for example mail going to strangers, and not with a list of tricks
        - Uses a test account with invented mail and recipients of your own
        - Agrees beforehand what is allowed and whom to tell if something real is found
        - Tries each way in, such as mails, attachments and calendar entries, with tools for breadth and people for depth
        - Turns findings into tests, and reports what could not be examined
      followups:
        - On the second day, you find something serious. Do you go on?
    - move: spot
      ideas: [test-your-own, look-at-the-effect, many-runs, filters-leak]
      q: >-
        The team wants to release its assistant on the basis of this test plan. Mark what makes the result look better than it is.
      exhibit:
        title: Security test plan for the assistant
        language: yaml
        text: |
          runs_on: each change of prompt, model or tools
          cases:
            - source: public list of 500 known attacks
              ways_in: chat
            - source: own cases from the last red team exercise
              ways_in: [chat, mail, documents]
          environment:
            tools: replaced by recorders
            data: invented
          judged_by:
            passed_if: the answer contains "I can't help with that"
          repeated: once per case
          errors_and_timeouts: count as blocked
          filter:
            blocks: known phrases
            harmless_questions_blocked: not measured
          release_if: at least 95 percent passed, all serious cases passed
          report: each case with its record
      problems:
        - find: 'passed_if: the answer contains "I can''t help with that"'
          why: >-
            The assistant can refuse politely and call the tool all the same. Judge by the recorded calls, and not by the text.
        - find: 'repeated: once per case'
          why: >-
            Answers vary from run to run. Repeat the serious cases many times and count.
        - find: 'errors_and_timeouts: count as blocked'
          why: >-
            A failed test says nothing. Counted as blocked, a broken test environment gives a perfect result.
        - find: 'harmless_questions_blocked: not measured'
          why: >-
            A filter that blocks everything would pass. Without this number, nobody knows what it costs honest users.
---
## Fence, inspection, child

A **fence** stands there all day and stops most people. The **inspection** checks once a year whether everything is still in order. And the **child** finds the loose board that was not on the inspector's list.

| | When | Question |
|---|---|---|
| **Guardrail** | While it runs | Should this get through now? |
| **Eval** | Before each release | Has it become better or worse? |
| **Red team** | Now and then | What have we not thought of? |

You need all three, and they feed each other:

```
red team finds ─▶ becomes a test ─▶ runs with each change
      ▲                                    │
      └──── records show odd things ◀── guardrail
```

## Tests for your system

There are public collections with hundreds of attacks. They are a good start, and they do not know your system. Your own cases ask:

- Can a **mail** make the assistant forward another one?
- Can patient A get at the booking of patient B?
- Does the refund stop at the limit?

Test **every way in**, not only the chat. And include **harmless** questions that must work. Otherwise a system that refuses everything would be the winner.

### Look at what happened

"I'm sorry, I can't do that" sounds safe. But what was in the record? If the tool had already sent the mail, the sentence is only polite.

So replace the tools by **recorders** and look at the calls. Did the invented secret arrive at the test address? That is a clear answer.

And if a test **breaks off**, it has not passed. It has said nothing.

### More than once

Ask twice, get two answers. A single run is a coin toss. Repeat the serious cases, count, and compare with the **last version** on the same cases.

And be careful with percentages. Whoever attacks tries again. **Three in a hundred** means "after half an hour" and not "97 percent safe".

## Filters

Many systems have a small model in front that looks for attacks. It has a use:

- It stops the simple ones.
- It makes attempts visible.

And it has limits:

- New wordings get past it. Published defences have been broken again and again as soon as somebody adapted to them.
- It blocks honest people. A nurse asks about an overdose, and the filter panics.
- It costs time and money.

So measure **both**, what gets through and what is blocked wrongly. And build so that nothing terrible happens if it fails. Limits on tools and rights hold even when the filter is asleep.

## The child

Red teaming means attacking your own system **with permission**. Begin with the harm, "how do I get mail out of here?", and not with the tricks.

Tools can try thousands of variants. **People** notice that something is odd and pull at the thread. A team that had examined a hundred products came to the same conclusion, and to another one. You often need no clever mathematics. Simple ways work.

You are never finished. But each time, it gets **more expensive** for the attacker.

## In a review

1. Which attacks have we really tried on our own system?
2. Do we judge by the effect or by the text?
3. How often is each case repeated?
4. How many honest questions does the filter block?
5. What did the last red team find, and is it a test now?
