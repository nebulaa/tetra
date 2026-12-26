---
title: Malicious packages
level: intermediate
needs: [dependencies.vulnerable-packages]
summary: |
  A malicious package is not a mistake. Someone wants it on your machine, through a similar name, a stolen maintainer account or a clash with your internal names. It often acts while it is being installed, before
  any test. Install exactly what was agreed, wait with new versions, stop install scripts, and keep credentials away from places where packages are installed.
sheets: [NPM_Security_Cheat_Sheet.md, Software_Supply_Chain_Security_Cheat_Sheet.md]
resources:
  - {title: "Mitigating supply chain attacks with pnpm", url: "https://pnpm.io/supply-chain-security", type: doc, source: pnpm}
  - {title: "Widespread supply chain compromise impacting npm", url: "https://www.cisa.gov/news-events/alerts/2025/09/23/widespread-supply-chain-compromise-impacting-npm-ecosystem", type: doc, source: CISA}
  - {title: "Secure installs with pip", url: "https://pip.pypa.io/en/stable/topics/secure-installs/", type: doc, source: Python Packaging Authority}
opener: >-
  You type the name of a package, and make one small typing mistake. The installation works without an error. Why should that worry you more than an error would?
ideas:
  - id: install-is-running
    title: When the harm happens
    idea: >-
      Often during installation. A package can bring scripts that run at once, on your computer or in the build, before anyone has used or tested it.
  - id: names-that-fool
    title: How a wrong package gets in
    idea: >-
      Through a name that looks right, by a typing mistake, by an AI assistant that invents a name, or by a public package that has the same name as your internal one.
  - id: good-package-gone-bad
    title: How a good package turns bad
    idea: >-
      Somebody takes over the maintainer's account and publishes a new version. Everything you checked about the project is still true, and the new version is harmful.
  - id: exactly-the-agreed
    title: What a lockfile does for you
    idea: >-
      It records the exact versions and their fingerprints. The build installs these or fails. Use the strict command, since the ordinary one may change the file.
  - id: patience
    title: Why waiting helps
    idea: >-
      Harmful versions are often found within hours or days. Whoever only takes versions that are some days old misses most of them.
  - id: nothing-to-steal
    title: What limits the damage
    idea: >-
      Most of these packages look for credentials. Install where there are none, without install scripts, and with few connections to the outside.
checks:
  - q: What is dependency confusion?
    a: An attacker publishes a public package with the name of your internal one, often with a higher version. A badly configured tool then takes the public one.
  - q: What is the difference between "npm install" and "npm ci"?
    a: "The second installs exactly what the lockfile says, and stops if it does not match package.json. The first may change the lockfile."
boss:
  questions:
    - ideas: [install-is-running, nothing-to-steal]
      q: >-
        "We tested the package in our build environment and only then used it in the product." Why may the damage have been done by then?
      rubric:
        - Install scripts and build tools run at once, in the test build already
        - The build environment often has credentials, and so does the engineer's computer
        - Taking the package out again does not bring back what was stolen
        - Suggests installing without scripts, in a job without secrets
      followups:
        - A package needs its install script to work. What now?
    - ideas: [names-that-fool]
      q: >-
        An AI assistant suggests adding a package named "fast-date-utils". You have never heard of it. What do you check before installing, and what would make you stop?
      rubric:
        - Whether it exists, since how long, by whom, and how much it is used
        - Whether the source is public and fits the published package
        - Stops if it is very new, almost unused, or close in name to something well known
        - Knows that attackers register names which assistants tend to invent
        - Asks whether the package is needed at all
      followups:
        - The assistant can also run commands on your computer. What changes?
    - ideas: [names-that-fool, exactly-the-agreed]
      q: >-
        Your company has internal packages with names like "billing-core". Explain the attack that this invites, and set things up so that it fails.
      rubric:
        - Someone publishes "billing-core" publicly with a higher version, and the tool prefers it
        - Internal packages get a prefix that belongs to the company
        - The tool is told that this prefix comes only from the internal registry
        - The lockfile with sources and fingerprints prevents an unnoticed change
      followups:
        - How might an attacker have learned the internal name?
    - ideas: [good-package-gone-bad, patience]
      q: >-
        A package with millions of users publishes a harmful version at night. Your lockfile has the old one, and your update tool runs at six in the morning. Walk through what happens with and without
        a waiting time.
      rubric:
        - Without one, the tool suggests the new version, and the test build for the suggestion already runs it
        - With one, the version is not considered for some days and is usually withdrawn by then
        - Mentions that urgent security repairs need a way round the waiting time, with a person's look
        - Knows that waiting relies on somebody else finding the problem
      followups:
        - If everybody waits, who finds it?
    - move: spot
      ideas: [exactly-the-agreed, install-is-running, names-that-fool, nothing-to-steal]
      q: >-
        This is how a service installs its packages. Mark what gives a harmful package a chance.
      exhibit:
        title: Installation, acme/bookings
        language: text
        text: |
          package.json
            "@qh/ui":           "4.2.0"
            "billing-core":    "^1.4.0"     (our own, internal registry)
            "express":         "5.1.0"

          .npmrc
            @qh:registry=https://packages.internal.example
            registry=https://registry.npmjs.org
            min-release-age=5

          build job
            permissions: contents read
            environment: NPM_TOKEN, AWS keys for the upload step
            run: npm install
      problems:
        - find: '"billing-core":    "^1.4.0"     (our own, internal registry)'
          why: >-
            The name has no company prefix, so the tool asks the public registry for it. Anyone can publish a billing-core 1.9.0 there.
        - find: 'environment: NPM_TOKEN, AWS keys for the upload step'
          why: >-
            The keys are there while the packages are installed, and every install script can read them. Upload in a separate job.
        - find: 'run: npm install'
          why: >-
            This may choose other versions than the lockfile and change it. Use npm ci, and do not run install scripts from packages you have not allowed.
    - ideas: [good-package-gone-bad, nothing-to-steal, install-is-running]
      q: >-
        A harmful package copies itself. It steals a maintainer's publishing token and uses it to infect all packages which that person maintains. How do you protect your company as a user, and how as a publisher?
      rubric:
        - As a user, exact versions, a waiting time, no install scripts, and no credentials where packages are installed
        - As a publisher, no lasting tokens, but publishing from the pipeline with a short-lived identity
        - A second factor and a person's approval for a new version
        - Knows which packages the company publishes and who can do so, and watches for unexpected versions
      followups:
        - An engineer has a publishing token on their laptop, "for emergencies". What do you say?
---

## Not a mistake

The last topic was about honest mistakes. This one is about packages that somebody **made** to harm you. The difference matters, because the right reaction is the opposite:

| | A flaw | Harmful on purpose |
|---|---|---|
| Problem is in | Old versions | Often the **newest** version |
| Harm happens | If someone uses the flaw | At once, often at **installation** |
| Right habit | Update quickly | Do not be the first |
| Afterwards | Update, done | Replace every credential on that machine |

## Installing is running

A package can bring scripts that run while it is being installed. That is practical for packages that have to build something. It also means that `npm install` can run a stranger's program, on your laptop or in the build, with everything it finds there.

No test comes before that. The test is later.

## How it gets in

**A name that looks right.** `expres` instead of `express`. The installation works, and you get what you asked for.

**A name that was invented.** AI assistants sometimes suggest packages that do not exist. Attackers register such names and wait. The name looks completely plausible, since a machine made it up to be plausible. This is called **slopsquatting**.

**A name of your own.** You have an internal package named `billing-core`. Somebody publishes a public one with the same name and a higher version. If your tool asks both places, it may take the public one. This is **dependency confusion**.

**A good package gone bad.** The most dangerous one. Somebody takes over the account of a maintainer and publishes a new version of a package that you have used for years. In September 2025, a worm called **Shai-Hulud** did this by itself. It searched infected machines for credentials, published them, and used the stolen npm access to infect more packages. More than 500 were affected.

## Protection, in layers

### 1. Exactly what was agreed

The **lockfile** lists each package with its exact version and a fingerprint. Use the command that insists on it:

```bash
npm ci                              # not: npm install
pip install --require-hashes -r requirements.txt
```

### 2. Wait

Harmful versions are often found within hours or days. So take only versions that have been out for some days:

| Tool | Setting | If you do nothing |
|---|---|---|
| npm | `min-release-age`, in days | No waiting |
| pnpm | `minimumReleaseAge`, in minutes | One day |
| Dependabot | `cooldown`, in days | Three days, but not for security updates |

These defaults were right at the end of 2026, and they have been changing. Look them up.

### 3. No install scripts

Only a few packages really need them. pnpm runs none unless you allow it. With npm, you have to ask for it, with `ignore-scripts` or a list of allowed packages.

### 4. Internal names with a prefix

`@yourcompany/billing-core`, and a setting that this prefix comes **only** from your own registry.

### 5. Nothing to steal

Nearly all of these packages look for the same things, which are cloud keys, tokens for the code platform, and publishing tokens. Install in a job that has none. This helps even against the harmful package that nobody has discovered yet.

## If it has happened

Removing the package is the smallest part. It has already run. Treat **every credential** on that machine as stolen, replace them, rebuild what was made there, and look for what was done with them.

## In a review

1. Does the build use the strict command and the lockfile?
2. How old must a version be before we take it?
3. Which packages may run scripts at installation?
4. Which credentials lie around where packages are installed, laptops included?
5. Do all our internal packages have the prefix?
