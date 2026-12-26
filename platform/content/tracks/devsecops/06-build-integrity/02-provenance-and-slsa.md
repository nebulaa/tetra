---
title: Provenance and SLSA
level: advanced
needs: [build-integrity.signing]
summary: |
  Provenance is a signed statement by the build system on how something was built, from which source, by which process. SLSA describes in levels how far such a statement can be trusted. Its use comes from
  comparing it with what you expect, and it leaves open whether the source itself was good.
sheets: [Software_Supply_Chain_Security_Cheat_Sheet.md, Dependency_Graph_SBOM_Cheat_Sheet.md]
resources:
  - {title: "SLSA, the build track", url: "https://slsa.dev/spec/v1.2/build-track-basics", type: doc, source: SLSA}
  - {title: "SLSA, verifying artifacts", url: "https://slsa.dev/spec/v1.2/verifying-artifacts", type: doc, source: SLSA}
  - {title: "Artifact attestations", url: "https://docs.github.com/en/actions/concepts/security/artifact-attestations", type: doc, source: GitHub}
opener: >-
  You find a program in your production system. It has the right name, and nobody remembers building it. What would you need to know in order to trust it, and who could tell you?
ideas:
  - id: birth-certificate
    title: What provenance is
    idea: >-
      A birth certificate for software. It says which source, which build system and which process made exactly this content.
  - id: written-by-builder
    title: Who has to write it
    idea: >-
      The build platform, and not the build's own steps. Otherwise, whoever takes over the build also writes its certificate.
  - id: levels
    title: What the SLSA levels mean
    idea: >-
      Level 1, there is a statement. Level 2, a hosted platform makes and signs it. Level 3, the platform is hardened, so that a build cannot forge it or influence another one.
  - id: compare-with-expected
    title: How it is used
    idea: >-
      Compare it with what you expect, which is this repository, this branch, this workflow. Statements that nobody compares with anything are only files.
  - id: what-it-leaves-open
    title: What it does not answer
    idea: >-
      Whether the source is good, and whether the packages are. A harmful change that was reviewed and merged gets a perfect certificate.
checks:
  - q: What is the difference between a component list and provenance?
    a: The list says what is inside. Provenance says where it comes from and how it was made.
  - q: Why is it not enough for a build script to write the statement itself?
    a: An attacker who controls the script can write anything. At higher levels, the platform makes the statement, out of reach of the build steps.
boss:
  questions:
    - ideas: [birth-certificate, compare-with-expected]
      q: >-
        Explain provenance to a colleague with an example, and tell them what the deployment has to do with it.
      rubric:
        - A signed statement that says from which source and by which process exactly this content was made
        - Belongs to a digest
        - The deployment checks the signature and compares repository, branch and workflow with what is expected
        - Refuses if it is missing or different
      followups:
        - Where do the expected values come from, and who may change them?
    - ideas: [written-by-builder, levels]
      q: >-
        An attacker takes over one step in the build. Compare what they can do at SLSA build level 1, 2 and 3.
      rubric:
        - At level 1, they can write any statement they like, since it protects against mistakes only
        - At level 2, the platform signs, so later changes are noticed, but a taken-over build may still influence what gets signed
        - At level 3, the signing is out of reach of the steps, and builds cannot influence each other
        - At all levels, they can put something harmful into this one build, and it is truthfully recorded
      followups:
        - If it is truthfully recorded, what is it good for?
    - ideas: [what-it-leaves-open]
      q: >-
        Name three attacks that a perfect certificate of origin does not stop, and say what helps against each.
      rubric:
        - A harmful change in the source, against which review and protected branches help
        - A harmful package, against which fixed versions, waiting and checking help
        - A flaw by mistake, against which tests, scanners and people help
        - A deployment that does not check, against which enforcement helps
      followups:
        - So why do it at all?
    - ideas: [levels, birth-certificate]
      q: >-
        A small open source project asks whether it should aim for SLSA level 3. What do you advise, and what do they gain at each step?
      rubric:
        - Begins with a hosted build platform and its ready-made statements, which is little work
        - That gives users the possibility to check the origin
        - Level 3 is often reachable with prepared workflows, if somebody maintains them
        - More useful first are strong sign-in for maintainers, reviews and protected publishing
      followups:
        - Nobody checks their statements at present. Should they still do it?
    - move: spot
      ideas: [compare-with-expected, written-by-builder, what-it-leaves-open]
      q: >-
        This is a statement about an image that is about to go to production. The rule says that releases of the bookings service come from the main branch of acme/bookings, through
        release.yml, on a machine of the platform. Mark what does not fit.
      exhibit:
        title: Provenance, simplified
        language: json
        text: |
          {
            "subject": {
              "name": "bookings",
              "digest": "sha256:4be1c07a9d"
            },
            "signedBy": "https://token.actions.githubusercontent.com",
            "build": {
              "repository": "acme/bookings",
              "ref": "refs/heads/hotfix-tuesday",
              "commit": "a81f2c9",
              "workflow": ".github/workflows/release.yml",
              "runner": "self-hosted",
              "trigger": "workflow_dispatch",
              "startedBy": "release-bot",
              "startedAt": "2026-11-03T02:14:09Z"
            }
          }
      problems:
        - find: '"ref": "refs/heads/hotfix-tuesday"'
          why: >-
            It was built from a side branch, so the change may never have been reviewed. Releases come from main.
        - find: '"runner": "self-hosted"'
          why: >-
            The rule asks for a fresh machine of the platform. On the company's own machine, an earlier job may have left something.
    - ideas: [compare-with-expected, birth-certificate, levels]
      q: >-
        You want no image to start in production without a proven origin. Where do you put the check, how do you introduce it, and what do you do with the exceptions?
      rubric:
        - Directly before the start, in the cluster or the deployment, so that there is no way round
        - First only reports, then refuses, service by service
        - Rules for each service say which repository and which workflow
        - Images from outside are checked once and brought in under the company's own statement
        - Exceptions have a reason and an end date
      followups:
        - The checking service itself is down. Do images start or not?
---

## The birth certificate

A signature says "**I** vouch for this". **Provenance** says more. It says "this was made **here**, from **this source**, by **this process**".

```
image sha256:4be1...
  from    example/shop, commit a81f2c9, branch main
  by      .github/workflows/release.yml
  on      a machine of the build platform
  signed  by the platform
```

Such a signed statement is called an **attestation**. A component list says what is **inside**. Provenance says where it **comes from**. You need both, for different questions.

## Who holds the pen

If the build script writes the certificate itself, then whoever controls the script controls the certificate. So the **platform** has to write it, out of reach of the steps that run in the build.

This is the central idea behind **SLSA** (say "salsa"), a framework by several companies and organizations. Its levels for builds:

| Level | What is there | Helps against |
|---|---|---|
| 0 | Nothing | |
| 1 | A statement about the build | Mistakes and confusion |
| 2 | Made and signed by a hosted build platform | Changes **after** the build |
| 3 | A hardened platform, with builds kept apart and signing out of their reach | Tampering **during** the build |

GitHub's own attestations reach level 2, according to GitHub. With reusable workflows that your company controls, level 3 is possible.

Since version 1.2, there is also a track for the **source**, which describes how changes to the code are controlled.

## Comparing

The certificate is useless if nobody reads it. Reading means **comparing with what you expect**:

```bash
gh attestation verify oci://registry.example/shop@sha256:4be1... \
  --repo example/shop \
  --signer-workflow example/shop/.github/workflows/release.yml
```

1. Is the signature real, and does it belong to **this** content?
2. Is it from a build platform that I trust?
3. Do **repository, branch and workflow** match what I expect for this product?

The third question needs a list. For each service, where may it come from? This list is worth protecting. Whoever can change it can make a stranger into a member of the family.

## What it does not answer

A harmful change that somebody reviewed and merged is built by the right workflow, from the right repository, on the right machine. **Its certificate is perfect.** The same goes for a harmful package that the build brings in.

Provenance closes the way **between** source and production. The two ends you have to look after separately.

It is still worth it. When something goes wrong, you know at once from which commit and which run a program came. Without that, this is where many investigations end.

## Where to check

As late as possible, directly **before the start**. In a Kubernetes cluster, there is a place for this, where every new program is checked before it is let in. In other systems, it is the deployment step. Then make sure that there is no other way in.

Introduce it quietly. For some weeks, it only reports what it **would** refuse. You will find images that nobody knew about. That alone is worth the effort.

## In a review

1. Who writes the certificate, and could a build step forge it?
2. Is it compared with an expected repository, branch **and** workflow?
3. Who may change the expected values?
4. Is there a way into production that does not check?
5. Which images in production have no known origin?
