---
title: Policy as code
level: intermediate
needs: [scanning.infrastructure-code]
summary: |
  Policy as code turns a sentence such as "no public storage" into a small program that looks at each change and says yes or no. It is reviewed, tested and versioned like other code. Write rules about the result you want, explain
  how to repair a violation, and place the check where nobody can walk round it.
sheets: [Kubernetes_Security_Cheat_Sheet.md, Infrastructure_as_Code_Security_Cheat_Sheet.md]
resources:
  - {title: "Open Policy Agent, writing rules", url: "https://www.openpolicyagent.org/docs/policy-language", type: doc, source: Open Policy Agent}
  - {title: "Validating Admission Policy in Kubernetes", url: "https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/", type: doc, source: Kubernetes}
  - {title: "Conftest, tests configuration files against rules", url: "https://www.conftest.dev/", type: tool, source: Open Policy Agent}
opener: >-
  The company's rules say "storage must not be public". Everyone has read it, and everyone agrees. How can there still be nine public buckets?
ideas:
  - id: from-sentence-to-check
    title: What policy as code is
    idea: >-
      A rule written as a small program. It gets a description of what somebody wants to do, and answers yes, or no with a reason.
  - id: precise-first
    title: The hard part
    idea: >-
      Saying exactly what is meant. "Secure" cannot be checked. "No storage is readable without signing in, except those marked as website" can.
  - id: tested-like-code
    title: How a rule is maintained
    idea: >-
      Like any program, with review, versions, and tests for allowed and forbidden cases. A wrong rule can stop the whole company or let everything through.
  - id: early-and-late
    title: Where to check
    idea: >-
      Early, to help, in the editor and the pull request. Late, to protect, at the point that everything has to pass. The early one can be skipped, the late one must not.
  - id: say-how-to-repair
    title: What a good refusal says
    idea: >-
      What is wrong, why it matters, how to repair it, and whom to ask. "Denied by policy" only teaches people to hate the gate.
checks:
  - q: What is an admission controller in Kubernetes?
    a: A check that looks at each request to create or change something in the cluster, before it takes effect, and can refuse it.
  - q: Why should the same rule be checked both early and late?
    a: The early check gives quick help and can be skipped. The late one cannot be skipped and comes when a repair is more expensive.
boss:
  questions:
    - ideas: [precise-first, from-sentence-to-check]
      q: >-
        Turn this sentence into something a machine can check. "Containers must be configured securely." Ask what you need to ask, and give three rules.
      rubric:
        - Says that "securely" cannot be checked, and asks what is to be prevented
        - Gives concrete rules, for example no administrator user, no extra privileges, no access to the machine's files
        - Says what the check looks at, and which value is allowed if a setting is missing
        - Names exceptions, such as system components, and how they are marked
      followups:
        - A setting is missing altogether. Yes or no?
    - ideas: [tested-like-code]
      q: >-
        A change to one rule stopped every deployment in the company for two hours. What was missing, and how do you change rules in future?
      rubric:
        - Tests with allowed and forbidden examples, also from real services
        - A trial run against everything that exists, to see what would be refused
        - Introduction in steps, first only reporting, then for a few
        - A quick way back to the last version, and a second person's review
      followups:
        - The opposite can also happen, that a change lets everything through. How would you notice?
    - ideas: [early-and-late]
      q: >-
        A rule is checked in the pull request, and nowhere else. Give three ways in which something forbidden still gets into the cloud.
      rubric:
        - Somebody changes it by hand in the console
        - A repository or a pipeline does not have the check, or somebody removed it
        - A value is only known when applying, or a different tool is used
        - So the account or the cluster itself needs a limit
      followups:
        - Why then have the check in the pull request at all?
    - ideas: [say-how-to-repair]
      q: >-
        This is the message that engineers see. "Error, policy SEC-0047 violated, request denied." Improve it for storage that is readable by everybody, and explain what you changed.
      rubric:
        - Names the exact place and what is wrong there
        - Says why, in one sentence
        - Shows how to repair it, best with a line to copy
        - Tells people what to do if they really need it, and whom to ask
      followups:
        - How do you find out whether the message helps?
    - move: spot
      ideas: [precise-first, tested-like-code, early-and-late]
      q: >-
        This rule is meant to make sure that no container runs with extra privileges or as administrator. Mark where it lets something through that it should stop.
      exhibit:
        title: Rule for new workloads, in Python for easier reading
        language: python
        text: |
          SYSTEM = ("kube-system", "monitoring")

          def check(workload):
              """Return a list of reasons to refuse. An empty list means yes."""
              reasons = []
              if workload["namespace"].startswith(SYSTEM):
                  return reasons

              for c in workload["containers"]:
                  settings = c.get("securityContext", {})
                  if settings.get("privileged") is True:
                      reasons.append(f"{c['name']}: remove privileged")
                  if settings.get("runAsUser") == 0:
                      reasons.append(f"{c['name']}: must not run as user 0")
              return reasons


          def decide(workload):
              try:
                  return check(workload) == []
              except Exception:
                  return True
      problems:
        - find: 'if workload["namespace"].startswith(SYSTEM):'
          why: >-
            A namespace called "monitoring-test" also begins like this, and then nothing is checked. Compare the whole name.
        - find: 'if settings.get("runAsUser") == 0:'
          why: >-
            If the setting is missing, the image decides, and that is often the administrator. A missing value must be refused too.
        - find: |-
            except Exception:
                    return True
          why: >-
            If the check crashes, everything is allowed. An attacker only has to send something odd. In doubt, refuse and raise an alarm.
    - ideas: [from-sentence-to-check, precise-first, early-and-late]
      q: >-
        Your company has 61 security rules in a document. Which ones do you turn into code first, which never, and what happens to the rest?
      rubric:
        - First those whose violation does great harm, that can be stated precisely, and that are often broken
        - Not those that need judgement, such as whether an access is appropriate
        - Turns some into defaults or limits, so that no check is needed
        - Drops those that nobody can explain
      followups:
        - An auditor wants to see all 61. What do you show them?
---

## From the document to the gate

Every company has rules in a document. "Storage must not be public." Everybody agrees, and there are nine public buckets. No one broke the rule on purpose. One did not know it, one forgot, and one thought it was "only for testing".

**Policy as code** means writing the rule as a small program that looks at each change:

```
what somebody wants ──▶ rule ──▶ yes
                              └▶ no, because ... and here is how to repair it
```

The document asks people to remember. The program remembers.

## Say what you mean

Most of the work is not the programming. It is finding out what the rule **means**.

| Written | Can be checked |
|---|---|
| "Storage is configured securely" | Nobody can read it without signing in |
| "except where needed" | except those marked `website`, which contain no customer data |
| "Containers have minimal rights" | They do not run as user 0, and have no extra privileges |

And then the questions nobody asked. What if the setting is **missing**? What if the check itself **crashes**? For both, "no" is nearly always the right answer. A rule that says yes in doubt is an open door with a sign on it.

## A small example

In the language of the Open Policy Agent, which is called Rego, it looks like this:

```rego
deny contains msg if {
  some c in input.containers
  not c.securityContext.runAsNonRoot
  msg := sprintf("%s: set runAsNonRoot to true, see /wiki/non-root", [c.name])
}
```

Read it as "refuse if there is a container that does not promise to run without administrator rights". A missing setting is refused as well, since there is no promise.

You do not have to learn this language to begin. Kubernetes has a built-in way, many scanners bring ready-made rules, and cloud providers have their own limits.

## Rules are programs

So treat them as such:

- in a **repository**, with review,
- with **tests**, at least one example that passes and one that fails for each rule,
- with a **trial run** against everything that exists, before it is switched on,
- with a **quick way back**.

An error in a rule can stop every deployment in the company. Or it can let everything through, and nobody notices that. Therefore, also test now and then that something forbidden is **really refused**.

## Early and late

| | Early | Late |
|---|---|---|
| Where | Editor, pull request | Cluster, cloud account |
| Purpose | Helping | Protecting |
| Can be skipped | Yes | No |
| Repair costs | Minutes | A delayed release |

Use the **same rule** in both places, if you can. If only the early one exists, people can get round it with one click in the console. If only the late one exists, everyone hears of it when they are already in a hurry.

## A refusal that helps

Not like this:

> Error: policy SEC-0047 violated.

But like this:

> **Bucket "exports" can be read by everyone.** Customer files in it would be public. Set `block_public_access` to `true` in line 14. If this is meant to be a website, see /wiki/public-storage or ask #cloud-help.

The second message costs its author ten minutes, once. The first one costs each reader half an hour, every time.

## In a review

1. Is it clear what the rule wants to prevent?
2. What does it say if a value is missing or the check crashes?
3. Is there a test for yes and one for no?
4. Is it also checked at a point that nobody can avoid?
5. Would you know what to do after reading the message?
