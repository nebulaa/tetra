---
title: Artifact registries
level: intermediate
needs: [build-integrity.signing]
summary: |
  The registry stands between build and production, and whoever can write to it can change what runs. Let only pipelines write, let nobody overwrite, and deploy by digest. Bring outside images and packages in through
  one place, where they can be checked, delayed and blocked.
sheets: [Software_Supply_Chain_Security_Cheat_Sheet.md, Docker_Security_Cheat_Sheet.md]
resources:
  - {title: "Preventing image tags from being overwritten in Amazon ECR", url: "https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-tag-mutability.html", type: doc, source: AWS}
  - {title: "Trusted publishing for npm packages", url: "https://docs.npmjs.com/trusted-publishers/", type: doc, source: npm}
  - {title: "Sigstore policy controller, checks images before they start", url: "https://docs.sigstore.dev/policy-controller/overview/", type: tool, source: Sigstore}
opener: >-
  A bakery checks every loaf before it goes into the store room. At night, the store room is open. In the morning, the loaves go to the shops without another look. Where is the mistake?
ideas:
  - id: between-build-and-run
    title: Why the registry matters
    idea: >-
      Everything that runs passes through it. Whoever can write there needs neither the source nor the pipeline to change production.
  - id: only-pipelines-write
    title: Who may write
    idea: >-
      Pipelines, each for its own product, with a short-lived identity. People read. Nobody overwrites or deletes without a trace.
  - id: names-that-stay
    title: Tags and digests
    idea: >-
      Forbid changing a tag once it is used, and deploy by digest. Then what was tested is what runs.
  - id: one-door-for-outside
    title: Images and packages from outside
    idea: >-
      Fetch them through one registry of your own. There they can be checked, delayed and blocked, and they are still there when the original disappears.
  - id: publishing-to-others
    title: If others install what you make
    idea: >-
      Then your registry account is a way into their systems. Publish only from the pipeline, without lasting tokens, and with a person's approval.
checks:
  - q: What does "immutable tags" mean in a registry?
    a: A tag that has been used cannot be put on another image. An attempt to push it again is refused.
  - q: What is the use of an internal registry for outside packages?
    a: There is one place to check, delay, block and look up what came in, and builds still work if the public registry does not.
boss:
  questions:
    - ideas: [between-build-and-run, names-that-stay]
      q: >-
        An attacker gets write access to your registry, and to nothing else. Describe two ways in which this becomes code in production, and what stops each.
      rubric:
        - Puts a used tag on their own image, and the next start of a service fetches it
        - Replaces a base image from which others build
        - Digests in the deployment and unchangeable tags stop the first
        - A check of signature and origin before the start stops both, and base images fixed by digest help as well
      followups:
        - A new copy of a running service starts at night. Does somebody have to deploy for the attack to work?
    - ideas: [only-pipelines-write]
      q: >-
        In your registry, 45 engineers may push images, "in case the pipeline is down". How do you change this without leaving them helpless in an emergency?
      rubric:
        - Looks in the records at who has really pushed by hand, and why
        - Only pipelines may write, each to its own repository
        - A separate place for experiments that production cannot reach
        - An emergency way with a second person, a time limit and a message to everybody
      followups:
        - One team pushes by hand every week. What might be the reason?
    - ideas: [one-door-for-outside]
      q: >-
        Teams fetch base images and packages directly from the internet. You suggest one internal door for it. What does it bring, what does it cost, and what could make people go round it?
      rubric:
        - Brings checking, a waiting time, blocking, and one place to look during an incident
        - Builds also work when the public registry is down or a package disappears
        - Costs running it, and it becomes important and a target itself
        - People go round it if it is slow or if new packages take days, so it must be quick and the normal setting
        - Closes the direct way for build machines
      followups:
        - Somebody needs a package today that is two hours old. What happens?
    - ideas: [publishing-to-others, only-pipelines-write]
      q: >-
        Your company publishes a small library that 9,000 other projects use. Four people can publish it, each with a token on their laptop. What are you worried about, and what do you change?
      rubric:
        - One infected laptop or stolen token is enough to reach all 9,000 projects
        - Publishes from the pipeline with a short-lived identity, and forbids tokens
        - A person confirms each version with a second factor
        - Gets told about every publication, and knows how to withdraw a version
      followups:
        - One of the four left the company in spring. What do you check?
    - move: spot
      ideas: [names-that-stay, only-pipelines-write, between-build-and-run]
      q: >-
        These are the settings of the image registry and the way services use it. Mark what lets somebody change production without a deployment.
      exhibit:
        title: Registry settings, account 555566667777
        language: yaml
        text: |
          repository: bookings
          encryption: kms
          scan_on_push: true
          tag_mutability: MUTABLE
          may_pull:
            - role/run-bookings
            - role/developers
          may_push:
            - role/release-bookings
            - role/developers
          delete_untagged_after_days: 30
          used_by:
            service: bookings
            image: bookings:stable
            pull_policy: always
      problems:
        - find: 'tag_mutability: MUTABLE'
          why: >-
            A tag that is already in use can be put on another image. Forbid it, so that a name keeps its meaning.
        - find: |-
            may_push:
              - role/release-bookings
              - role/developers
          why: >-
            Every engineer, and everyone with a stolen account, can store an image that no pipeline has built or checked. Only the release role should write.
        - find: 'image: bookings:stable'
          why: >-
            The service fetches whatever is called stable at each start. Name the digest, and change it only by a deployment.
    - ideas: [names-that-stay, one-door-for-outside, between-build-and-run]
      q: >-
        During an incident, you want to know which image ran in the bookings service on 3 November at two in the morning, and to have a look at it. What must have been set up beforehand?
      rubric:
        - The deployment records the digest with its time, not only the tag
        - Tags are not changed, and images that were used are not deleted for a long enough time
        - The registry records who wrote what and when
        - The origin and the list of components can be found by digest
      followups:
        - The clean-up rule has deleted the image. What can still be found out?
---

## The store room

```
source ─▶ build ─▶ REGISTRY ─▶ production
reviewed   signed   (?)         starts what it finds
```

You check changes and protect the pipeline. Then the result goes into a **registry**, the warehouse for images and packages. Production fetches from there, again and again, at each start, at night too, by itself.

Whoever can write to the registry needs **nothing else**. No source, no pipeline, no deployment. They change the label, and wait for the next start.

## Who may write

| | Read | Write |
|---|---|---|
| Release pipeline of a service | | Its own repository only |
| The service itself | Its own repository | |
| Engineers | Yes | No |
| Everyone, for experiments | A separate place | A separate place |

"In case the pipeline is down" is a good point and a bad rule. Plan a way for emergencies, and make it a loud one.

## Labels and fingerprints

- A **tag** like `stable` or `2.4` is a label. In many registries, it can be moved.
- A **digest** is the content itself.

So do two things. Switch on **immutable tags**, so that a used label stays where it is. And name the **digest** when you deploy. Then what was tested is what runs, even at a restart in the middle of the night.

If a few labels have to move, some registries allow exceptions for certain names. Then nothing in production may use these.

## One door for what comes from outside

Without a rule, every build fetches base images and packages directly from the internet. An **own registry** in between gives you one place where you can

- **delay**: new versions only after some days,
- **check**: flaws, signatures, licences,
- **block**: this version, for everybody, at once,
- **look up**: who fetched it, and when?

It also keeps working when the public registry does not, or when a package vanishes.

The door only helps if it is the **normal** way. If it is slow, people will find another. So make it the default, make it quick, and then close the direct way for build machines. Remember that it is a target itself.

## If others install your product

Then the direction is reversed. Your registry account is a way into **their** systems. In attacks like the worm of September 2025, stolen publishing tokens were what spread it.

- **Publish from the pipeline** with a short-lived identity. npm calls this trusted publishing.
- **Forbid tokens** for the package, so that an old one on some laptop is worth nothing.
- Let a **person confirm** the version. With npm, a pipeline can put a version on a stage, and a maintainer releases it with a second factor.
- **Be told** about each publication. A version that nobody planned is an alarm.

## Clean up, but not everything

Old images cost money and are full of old flaws. Delete them, but not those that were in production recently. In an investigation, you will want exactly that one.

## In a review

1. Who can write to the registry, by role and by name?
2. Can a used tag be changed?
3. Do deployments name a digest?
4. By which ways do outside images and packages come in?
5. Could we get back the image that ran three months ago?
