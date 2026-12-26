---
title: SBOMs and updates
level: beginner
needs: [dependencies.vulnerable-packages]
summary: |
  When a flaw in a common library becomes known, the first question is where you have it. A list of components, an SBOM, for each release answers it in minutes, if it was made from the finished product and you know where that
  release is running. The list does not make anything safe. It makes you quick.
sheets: [Dependency_Graph_SBOM_Cheat_Sheet.md, Vulnerable_Dependency_Management_Cheat_Sheet.md]
resources:
  - {title: "CycloneDX, a standard for component lists", url: "https://cyclonedx.org/", type: doc, source: OWASP}
  - {title: "SPDX, a standard for component lists", url: "https://spdx.dev/", type: doc, source: Linux Foundation}
  - {title: "Dependency-Track, keeps the lists and watches them", url: "https://dependencytrack.org/", type: tool, source: OWASP}
opener: >-
  It is Friday evening. The news says that a library used everywhere has a terrible flaw. Your director asks one question. "Are we affected?" How long would your answer take today?
ideas:
  - id: where-is-it
    title: The question behind it all
    idea: >-
      Where do we have this library, in which version, and where is it running now? Without a list, somebody asks 200 teams, and half of them answer.
  - id: what-is-in-the-list
    title: What an SBOM is
    idea: >-
      A list of all components of one release, with versions and who needs whom, in a format that programs can read. Like the ingredients on a packet of biscuits.
  - id: made-from-the-result
    title: When to make it
    idea: >-
      For each release, and from the finished product. A list made from the source misses what the base image brings and what the build adds.
  - id: linked-to-running
    title: What makes it useful
    idea: >-
      Knowing which release runs where. A perfect list of a release that nobody can find does not answer the question.
  - id: not-a-seal
    title: What it does not say
    idea: >-
      That the software is safe, or that the list is complete. Something missing from the list can still be in the product.
checks:
  - q: What does SBOM stand for?
    a: Software bill of materials, a list of the components in a piece of software that machines can read.
  - q: What is a VEX document?
    a: A statement by the maker on whether a certain flaw affects a certain product, for example because the affected part is not used.
boss:
  questions:
    - ideas: [where-is-it, linked-to-running]
      q: >-
        It is Friday evening, a widely used library has a serious flaw, and your company has 200 services. Describe the first two hours with a good inventory, and then without one.
      rubric:
        - With one, a search gives affected releases and where they run, and work starts with those reachable from outside
        - Without one, teams are asked, code is searched, and images are scanned one by one
        - Indirect and bought software is easily forgotten without a list
        - Also uses the search to say with reasons who is not affected
      followups:
        - A supplier's product is not in your inventory. How do you find out?
    - ideas: [made-from-the-result, what-is-in-the-list]
      q: >-
        A team creates its list from the package file in the repository. Name three things that ship with the product and are missing from the list.
      rubric:
        - Packages of the operating system in the base image
        - Code copied into the repository, or libraries inside other files
        - Things loaded during the build, or the language's own runtime
        - Makes the list from the finished image and compares it with the source
      followups:
        - How would you check now and then whether the list is complete?
    - ideas: [not-a-seal]
      q: >-
        A supplier sends you a signed SBOM and writes "this shows that our product is secure". What does it show, and what do you ask?
      rubric:
        - It shows which components they say are inside, and with the signature that it comes from them
        - It does not show that the list is complete or the components are free of flaws
        - Asks how it was made, whether it belongs to exactly this version, and how fast they repair
        - Compares it with known flaws oneself, and asks about those found
      followups:
        - They answer that none of the flaws affects them. What would convince you?
    - ideas: [linked-to-running, where-is-it]
      q: >-
        Every build creates a list and stores it as a file next to the build. After a year there are 40,000 files, and nobody has opened one. How do you make something useful out of it?
      rubric:
        - Collects them in one place that can be searched
        - Links each list to the release's digest, and that to where it runs
        - Compares the lists of running releases with new flaws every day, and informs the owners
        - Practises the Friday question and measures how long it takes
      followups:
        - Which old lists can be deleted?
    - move: spot
      ideas: [made-from-the-result, linked-to-running, not-a-seal]
      q: >-
        Mark the parts of this procedure because of which the company would give a wrong answer on Friday evening.
      exhibit:
        title: How we keep our component lists
        language: text
        text: |
          1. The list is made in CycloneDX format by a tool.
          2. It is made from package.json when the repository is created.
          3. It contains names, versions and who needs whom.
          4. It is signed together with the digest of the image.
          5. All lists go into one searchable database.
          6. The database shows the newest release of each service.
          7. What runs in production is known to the teams.
          8. If a library is not in the list, we report "not affected".
      problems:
        - find: '2. It is made from package.json when the repository is created.'
          why: >-
            It is old after the first change, and does not know the base image. Make it for each release from the finished product.
        - find: '7. What runs in production is known to the teams.'
          why: >-
            On Friday evening, the teams are at home. The newest release is not always the one that is running. Record which digest runs where.
        - find: '8. If a library is not in the list, we report "not affected".'
          why: >-
            Missing from the list does not mean missing from the product. For serious flaws, look into the image itself as well.
    - ideas: [what-is-in-the-list, not-a-seal, linked-to-running]
      q: >-
        Management asks what the effort for component lists is good for, since "it doesn't stop a single attack". Give an honest answer.
      rubric:
        - Agrees that the list itself stops nothing
        - It shortens the time between news and repair, which is when attackers are at work
        - It shows old, abandoned and duplicated components in quiet times
        - Customers and rules increasingly ask for it
        - The effort is only worth it if someone uses the lists
      followups:
        - How would you show after a year that it was worth it?
---

## Friday evening

In December 2021, a flaw was found in Log4j, a small library that writes logs. It was in an enormous number of Java programs, often three or four levels deep. An attacker only had to send a certain text.

Many companies did not lose the first days on repairing. They lost them on the question **"where do we have it?"**

## The list of ingredients

An **SBOM**, a software bill of materials, is a list of everything in one release:

```json
{
  "component": "text-tools",
  "version": "2.3.1",
  "hash": "sha256:9f2c...",
  "neededBy": ["report-maker"]
}
```

That is simplified. Real lists use a standard format, so that programs can read them. The two common ones are **CycloneDX** and **SPDX**. Which one you choose matters less than that you use one.

The line "needed by" is worth a lot. It tells you **which** of your thirty packages brings the problem with it, and so what you have to update.

## When, and from what

- **For each release.** Yesterday's list describes yesterday's product.
- **From the finished product**, so from the image, and not only from the package file. The operating system in the base image also has a few hundred components.
- **Tied to the digest** of that product, best with a signature. Otherwise you have a list and do not know what it is a list of.

## The missing half

Now you know what is in release 4.7.2. Is it running? Where? For how long yet?

```
flaw ─▶ component ─▶ release ─▶ running where ─▶ owner
        └─── the SBOM ───┘     └── your inventory ──┘
```

Many companies build the left half and forget the right one. Then they have 40,000 files, and on Friday evening they ask 200 teams all the same.

## What it is not

- **Not a seal of quality.** A product can have a perfect list and be full of holes.
- **Not a proof of completeness.** Tools overlook copied code and unusual packages. "Not in the list" does not mean "not in the product".
- **Not protection.** It stops nothing. It makes you **quick**.

If a component has a flaw that does not affect your product, there is a format for this as well. A **VEX** statement says "not affected, because this function is never called". If a supplier gives you one, look at the reason.

## Who asks for it

Customers do, more and more, and so do governments. In the European Union, makers of digital products have had to **report** flaws that are being used in attacks since 11 September 2026, with a first warning within 24 hours. You can only do that if you know what is in your product.

## Practise it

Choose a library today. Stop the time until you know which running services contain it. If it takes ten minutes, good. If it takes three days, you now know what to work on.

## In a review

1. Is there a list for each release, made from the finished product?
2. Do we know which release runs where?
3. Are the lists compared with new flaws every day, and who hears about it?
4. Do we know the same about software that we buy?
5. How long did the last Friday question take?
