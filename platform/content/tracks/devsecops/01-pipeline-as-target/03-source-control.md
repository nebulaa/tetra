---
title: Source control security
level: beginner
needs: [pipeline-as-target.how-ci-cd-works]
summary: |
  Everything a pipeline ships begins in the repository, so its settings decide who can change the product. Require a review by someone other than the author of the last change, let no
  one push to the main branch directly, not even administrators, give sensitive files their own owners, and secure the accounts behind it all. Check old access, outside applications and
  what happens in an emergency.
sheets: [CI_CD_Security_Cheat_Sheet.md, GitHub_Actions_Security_Cheat_Sheet.md]
resources:
  - {title: "Available rules for rulesets", url: "https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets", type: doc, source: GitHub}
  - {title: "About code owners", url: "https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners", type: doc, source: GitHub}
  - {title: "OpenSSF Scorecard, checks a repository's habits", url: "https://github.com/ossf/scorecard", type: tool, source: OpenSSF}
opener: >-
  In your team, every change is reviewed by a colleague before it goes live. It is a good habit that everyone keeps. What is the difference between a habit and a
  rule, on the day when someone else is using a colleague's account?
ideas:
  - id: habit-or-rule
    title: What makes a review count
    idea: >-
      The platform enforces it. A habit protects against mistakes. Only a rule protects against someone who does not want to be seen.
  - id: gaps-in-the-review
    title: How a review can be bypassed
    idea: >-
      Approve first and change afterwards, approve one's own change through a second account, or have an administrator skip the rule. Close each of these in the
      settings.
  - id: owners-for-dangerous-files
    title: Files that need a special look
    idea: >-
      Workflows, deployment scripts, access rules, infrastructure, and the file that names the owners. Changes there need someone who understands them.
  - id: accounts-behind-it
    title: What stands behind each approval
    idea: >-
      A person's account. Require strong second factors, remove people who have left, and look at tokens, keys and outside applications, which bypass the login.
  - id: way-for-emergencies
    title: When it has to be quick
    idea: >-
      Plan a fast way that leaves a trace, such as a named group, a message to everybody and a review afterwards. Without one, people switch the rule off and forget it.
  - id: name-is-not-proof
    title: What a name on a commit proves
    idea: >-
      Nothing. Anyone can write any name into a commit. A signature ties it to a key, and the push is tied to an account.
checks:
  - q: What does a CODEOWNERS file do?
    a: It names people or teams for paths in a repository. With the matching rule, changes there need their approval.
  - q: Why should approvals be dismissed when new commits are added?
    a: Otherwise someone can have a harmless change approved and then add something else before it is merged.
boss:
  questions:
    - ideas: [habit-or-rule, gaps-in-the-review]
      q: >-
        A repository requires one approval. Show three ways in which a single person can still get their own change into main, and the setting that closes each.
      rubric:
        - Adds something after the approval, closed by dismissing old approvals or requiring approval by someone other than the last person to push
        - Uses an administrator's right to skip the rule, closed by applying it to administrators as well
        - Uses a second account, a bot or an application to approve, closed by looking at who may approve
        - Changes the workflow or the rules themselves, closed by code owners and few administrators
      followups:
        - Two people work together to cheat. What helps then?
    - ideas: [owners-for-dangerous-files]
      q: >-
        Write in words which paths in a web application's repository you would give special owners, and why. How do you prevent these owners from becoming a bottleneck?
      rubric:
        - Workflows and deployment scripts, infrastructure, login and access code, the owners file, and settings for dependencies
        - Each decides what runs with great rights or who may do what
        - Owners are teams of several people, not one person
        - The list stays short, so that approval still means something
      followups:
        - What happens if somebody deletes a line from the owners file?
    - ideas: [accounts-behind-it]
      q: >-
        All engineers use hardware keys to sign in to the code platform. How might an attacker still get at the code?
      rubric:
        - Personal access tokens and SSH keys work without the second factor
        - A stolen browser session or a compromised laptop
        - Outside applications that were allowed access at some time
        - Former employees, or outside people with access to a single repository
      followups:
        - How would you find and clean up old tokens?
    - ideas: [way-for-emergencies]
      q: >-
        At two in the morning, production is down. One engineer has the fix and nobody is there to review. What should your process allow, and what must follow?
      rubric:
        - There is a planned way for this which one person can use
        - It is loud, so that others are told at once, and it is recorded
        - A review follows on the next day, for all of the change
        - The normal rule is back afterwards by itself and does not depend on memory
      followups:
        - The emergency way has been used eleven times this month. What does this tell you?
    - move: spot
      ideas: [gaps-in-the-review, owners-for-dangerous-files, habit-or-rule]
      q: >-
        These are the protection settings of a repository that deploys to production. Mark the ones through which a single stolen account can get code in.
      exhibit:
        title: Ruleset for main, acme/bookings
        language: yaml
        text: |
          target: main
          require_pull_request: true
          required_approvals: 1
          dismiss_approvals_on_new_commits: false
          require_code_owner_review: true
          required_checks: [test, lint]
          block_force_push: true
          block_deletion: true
          may_bypass: [administrators, release-bot]
          code_owners: |
            /infra/              @acme/platform
            /auth/               @acme/platform
            /.github/CODEOWNERS  @acme/platform
      problems:
        - find: 'dismiss_approvals_on_new_commits: false'
          why: >-
            The author can have something harmless approved, then add another commit and merge it. The approval still counts.
        - find: 'may_bypass: [administrators, release-bot]'
          why: >-
            One stolen administrator account, or the bot's token, skips every rule here. Apply the rules to everyone, and keep a separate, loud way for emergencies.
        - find: |-
            /infra/              @acme/platform
          why: >-
            The list of owners leaves out /.github/workflows/. Those files decide what runs with the deployment rights, so they need an owner too.
    - ideas: [name-is-not-proof, accounts-behind-it, gaps-in-the-review]
      q: >-
        A harmful commit in your repository bears the name of a colleague who swears that they did not write it. How do you find out what happened?
      rubric:
        - The name in a commit is free text and proves nothing
        - The platform's records show which account or token pushed it, when and from where
        - Checks whether it was signed and with which key, and how it got through the review
        - If the account was used by somebody else, ends its sessions and tokens and looks for other changes
      followups:
        - Would requiring signed commits have prevented it?
---

## The source is the product

If a merge goes live by itself, then **whoever can merge can change production**. So the settings of the repository are security settings.

## From habit to rule

Most teams review each other's work. It catches mistakes, because honest people take part. An attacker with a stolen account does not take part. So the **platform** has to insist:

| Rule | Closes |
|---|---|
| Changes to `main` only through a pull request | Pushing directly |
| At least one approval | Doing it alone |
| New commits cancel earlier approvals | "Approve this" and then adding something |
| Approval by someone other than the last person to push | Approving one's own addition to somebody else's pull request |
| Tests must pass | Merging something broken |
| No force push, no deletion | Rewriting history |
| **It applies to administrators too** | One powerful stolen account |

The last row is the one most often left open. If administrators or a bot may skip the rules, then the rules are as strong as that one account.

## Some files count for more

A change of text on the help page and a change to the deployment workflow should not have the same review. A **CODEOWNERS** file names who has to agree for certain paths:

```
/.github/             @example/platform
/infra/               @example/platform
/src/auth/            @example/security
```

`/.github/` includes the workflows and the CODEOWNERS file itself. Forget that, and someone removes the owner first and makes the change afterwards.

Name **teams** and not single people, and keep the list short. If everything needs a special approval, everything gets approved without a look.

## The accounts behind it

An approval is worth as much as the account that gave it.

- **Second factor** for everybody, best with passkeys or hardware keys.
- **Tokens and SSH keys** work without that second factor. Limit what they may do, let them expire, and list them now and then.
- **Outside applications** that someone allowed two years ago can often read everything.
- **People who left**, contractors, and guests in single repositories.
- **Default rights.** Not everyone needs to be able to write to every repository.

## Who wrote this?

```
git config user.name "Someone Else"
```

That is all it takes. The name on a commit is a text field. A **signed commit** shows that the holder of a key made it. The platform's **audit log** shows which account pushed. When you investigate, believe those two and not the name.

## Emergencies

At two in the morning, nobody is awake to review. If you have not planned for that, somebody will switch off the protection and forget to switch it on again.

So plan a way: a small group may skip the review, **everybody is told at once**, and the change is reviewed the next morning. If this way is used every week, then it is no longer for emergencies, and the normal way is too slow.

## In a review

1. Can any single account get code into `main`? Try to think of every way.
2. Do the rules apply to administrators and bots?
3. Who must agree to a change of a workflow?
4. Which tokens and applications can write, and who still uses them?
5. When was a protection last switched off, and who noticed?
