---
title: Unsafe model files
level: advanced
needs: [foundations.owasp-llm-top-10]
summary: |
  A model file is not just numbers. Formats based on Python pickle can run arbitrary code when
  loaded, so downloading and loading an untrusted model can compromise the machine. Safer
  formats such as safetensors hold only tensors. Beyond the file format, you need to know who
  published a model, pin and verify the exact version, and recognise that even a clean file can
  contain a model trained with a backdoor.
sheets: [Deserialization_Cheat_Sheet.md, Software_Supply_Chain_Security_Cheat_Sheet.md, Secure_AI_Model_Ops_Cheat_Sheet.md]
resources:
  - {title: "LLM04 Supply Chain", url: "https://genai.owasp.org/llm2026/llm042026-supply-chain/", type: doc, source: OWASP}
  - {title: "Pickle scanning on the Hugging Face Hub", url: "https://huggingface.co/docs/hub/security-pickle", type: doc, source: Hugging Face}
  - {title: "safetensors", url: "https://github.com/safetensors/safetensors", type: tool, source: Hugging Face}
  - {title: "SLSA, supply-chain levels for software artifacts", url: "https://slsa.dev/", type: doc, source: OpenSSF}
opener: >-
  You find a USB stick in the car park. It says 'holiday photos'. Would you plug it in? And how is a model from
  the internet different?
ideas:
  - id: loading-runs-code
    title: What loading can do
    idea: >-
      Some formats are programs in disguise. A pickle file can run any code when it is loaded, with your rights.
  - id: safe-format
    title: What a safe format gives
    idea: >-
      Formats such as safetensors contain only numbers. Loading them starts nothing. What the numbers do is
      another question.
  - id: name-is-not-origin
    title: Who made it
    idea: >-
      A name on a platform is not proof. There are lookalikes, and an abandoned name can be taken over by
      somebody else.
  - id: pin-and-copy
    title: How to get it in
    idea: >-
      Fix the exact version by its commit or digest, and keep a copy in your own store. Then what you tested is
      what you use.
  - id: more-than-weights
    title: What belongs to a model
    idea: >-
      Code, tokenizer, settings and adapters come along. The option to trust foreign code makes the safe format
      pointless.
  - id: clean-can-be-bad
    title: What no scan finds
    idea: >-
      A backdoor in the weights. A clean file can still misbehave, so test it, and limit what it decides.
checks:
  - q: Why is loading a pickle file from an untrusted source dangerous?
    a: Unpickling can execute arbitrary code embedded in the file, so loading the model can run an attacker's code with your privileges.
  - q: What does safetensors change?
    a: It stores only tensor data and metadata in a simple format with no code execution on load.
boss:
  questions:
    - ideas: [loading-runs-code]
      q: Explain how a model file can compromise the machine that loads it.
      rubric:
        - Common formats use Python pickle for serialization
        - Unpickling can invoke arbitrary code specified in the file
        - Loading an attacker-supplied model therefore runs their code with the loader's privileges
        - Mitigate by using safe formats, scanning, and loading untrusted models only in isolated environments
      followups:
        - Why is scanning for malicious pickles not a complete answer?
    - ideas: [name-is-not-origin, pin-and-copy]
      q: What does provenance mean for a model, and how do you establish it?
      rubric:
        - Knowing who produced the model, from what data and code, and that the artifact has not been altered
        - Verify the publisher's identity and prefer official organization accounts
        - Pin to a specific revision or hash and verify it on download
        - Keep an inventory of models, versions and sources, as with software dependencies
      followups:
        - What is the model equivalent of typosquatting?
    - ideas: [clean-can-be-bad, more-than-weights]
      q: A model file is in a safe format and verified. What supply chain risks remain?
      rubric:
        - The weights themselves may contain a backdoor or biased behaviour from poisoned training
        - Accompanying code, such as custom model code or loaders, may still execute
        - Adapters, tokenizers and configuration files are part of the supply chain too
        - Behavioural evaluation before deployment and monitoring afterwards are still needed
      followups:
        - What does the "trust remote code" option in model loaders do, and what is your policy on it?
    - ideas: [safe-format, loading-runs-code]
      q: >-
        Your team has 40 old models as pickle files, and nobody knows any more where some of them came from. How do you get out of this without stopping work?
      rubric:
        - Makes a list with origin, use and owner, and retires what nobody uses
        - Loads files of unknown origin only in an isolated machine without network and keys
        - Converts them there to a safe format, and compares the results before and after
        - Sets loaders so that only pure weights are accepted, and lets the pipeline refuse pickle for new models
      followups:
        - The conversion succeeded. Is the model trustworthy now?
    - ideas: [name-is-not-origin, more-than-weights]
      q: >-
        A model you have been using for a year comes from a small company that has closed. The name on the platform still exists. What can happen, and how do you prepare?
      rubric:
        - Somebody else can register the name that has become free, and put their own model there
        - Whoever loads by name gets the new one without noticing
        - Loads by exact version from their own copy
        - Plans for a model that nobody maintains any more, for example by replacing it
      followups:
        - How do you find all places in your code that load a model by name?
    - move: spot
      ideas: [loading-runs-code, pin-and-copy, more-than-weights, name-is-not-origin]
      q: >-
        This is how a service loads its model at the start. Mark what could run foreign code or bring in something else than what was tested.
      exhibit:
        title: Start of the reminder service, acme/assistant
        language: python
        text: |
          MODEL = "friendly-writer-fan/kind-reminders"

          def load_model():
              tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=TESTED_COMMIT)
              model = AutoModelForCausalLM.from_pretrained(
                  MODEL,
                  revision="main",
                  trust_remote_code=True,
              )
              style = torch.load(
                  download("https://files.example/style-adapter.pt"),
                  weights_only=False,
              )
              model.load_state_dict(style, strict=False)
              return tokenizer, model

          def remind(visit: Visit) -> str:
              text = generate(load_model(), visit.facts, max_tokens=300)
              return escape(text)
      problems:
        - find: 'revision="main",'
          why: >-
            "main" is whatever is there today. Use the tested commit, as for the tokenizer, from your own store.
        - find: 'trust_remote_code=True,'
          why: >-
            Runs Python code from the model's repository with the rights of the service. Do without it, or review the code and fix its version.
        - find: 'download("https://files.example/style-adapter.pt"),'
          why: >-
            An adapter from any address, without a digest. It belongs to the model and changes its behaviour.
        - find: 'weights_only=False,'
          why: >-
            Turns off the protection of the loader, so the file may run any code when it is loaded.
---
## The stick in the car park

Nobody plugs in a stick they have found. But a model from the internet, with four stars, is loaded without a thought. "It is only numbers."

Is it?

## Files that do something

Many older models are stored as **pickle**. That is a Python format, and it can contain more than data. When it is loaded, it may **run code**, whatever the author put in. With your rights, on your computer, before you have asked the model a single question.

This is not theory. In 2024, researchers found about a hundred models on a large platform that contained harmful code. One of them opened a connection to the attacker as soon as it was loaded.

| | Can loading run code? |
|---|---|
| `pickle`, older `.pt`, `.pkl`, `.bin` | Yes |
| The same, with the loader set to weights only | Greatly restricted |
| `safetensors` | No, contains only numbers |

Newer versions of PyTorch load only weights by default. You can turn this off, and many old examples on the internet do.

There are scanners for pickle files. The platform that runs one says itself that it does not find everything.

## Back door number two

A model often comes with **code**, for example if its structure is new. Then there is an option called `trust_remote_code`. It means exactly what it says. The safest format is useless if you run foreign code next to it.

Tokenizer, settings and **adapters**, small additions that change a model, belong to it too. They need the same care.

## Who is behind it?

- **Lookalikes.** One letter different from the well-known name.
- **Names that have become free.** An account is deleted, somebody else registers the name, and from then on, everybody who loads the model **by name** gets theirs. Researchers showed this in 2025, even with large cloud platforms.
- **Stars and downloads** can be bought.

So go by the publisher's own website, and not by the search.

## How to bring one in

```
internet ─▶ checking station ─▶ your own store ─▶ services
            isolated, no keys     fixed version, digest
```

1. **Choose** a publisher you can name, and read the licence.
2. **Fetch** an exact version by its commit, never `main`.
3. **Open** it in an isolated place first. Convert it to a safe format if necessary.
4. **Test** how it behaves for your task.
5. **Store** it with its digest, and load it only from there.
6. **Write down** where it came from and who uses it.

It is the same path as for packages.

## What remains

A safe format and a correct digest say that the file is **unchanged** and **does nothing when loaded**. They do not say that the model is good. It may have been trained with a backdoor, and no scan will find that.

So test it with your own cases, and do not let it decide alone where somebody could gain from it.

## In a review

1. Which formats do we load, and is the protection on?
2. Is there a `trust_remote_code` anywhere?
3. Do we load by name or by exact version?
4. Would we still work if the page were gone tomorrow?
5. Could we say within an hour where a certain model is used?
