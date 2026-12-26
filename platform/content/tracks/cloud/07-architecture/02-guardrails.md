---
title: Cloud guardrails
level: architect
needs: [architecture.landing-zones]
summary: |
  A preventive guardrail makes the wrong thing impossible, for example an SCP that denies
  disabling CloudTrail. A detective guardrail notices the wrong thing after it happens, for
  example a Config rule that flags an unencrypted volume. Prevention is stronger but can block
  legitimate work. Detection is flexible but leaves a window. Mature programmes add checks in
  the pipeline before deployment, and automatic remediation after, and choose per risk.
sheets: [Infrastructure_as_Code_Security_Cheat_Sheet.md]
resources:
  - {title: "Service control policies", url: "https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html", type: doc, source: AWS}
  - {title: "AWS Config managed rules", url: "https://docs.aws.amazon.com/config/latest/developerguide/evaluate-config_use-managed-rules.html", type: doc, source: AWS}
  - {title: "Open Policy Agent", url: "https://www.openpolicyagent.org/docs", type: tool, source: OPA}
  - {title: "Checkov, static analysis for infrastructure as code", url: "https://github.com/bridgecrewio/checkov", type: tool, source: Checkov}
opener: >-
  Engineers sometimes make storage buckets public by accident. You could make that impossible, or get an alert
  when it happens. Which would you pick, and when might the other be better?
ideas:
  - id: stop-or-notice
    title: Two kinds of guardrail
    idea: >-
      One makes the wrong thing impossible. The other notices it afterwards. Stopping leaves no gap and
      tolerates no exceptions. Noticing lets work go on and leaves a window open.
  - id: choose-by-legitimacy
    title: How to choose
    idea: >-
      Ask whether anyone ever has a good reason to do it. If never, stop it. If sometimes, notice it, find out
      why, and fix it fast.
  - id: many-places-to-check
    title: Where a check can sit
    idea: >-
      In the editor, the pull request, the pipeline, the cloud itself, and after the fact. Early is cheap and
      friendly. Late catches what went round the earlier ones.
  - id: pipeline-can-be-skipped
    title: Why pipeline checks are not enough
    idea: >-
      Somebody with console access, a stolen key or an older pipeline never passes through them. The rule in the
      cloud applies to everybody.
  - id: try-before-enforcing
    title: Introducing a rule without an outage
    idea: >-
      Check the logs for who would have been stopped. Try it on one unit, announce it, then widen. A rule that
      breaks production once is remembered for years.
  - id: exceptions-teach
    title: What repeated exceptions mean
    idea: >-
      Many requests for the same exception point at the rule. Make a safe way to do what they need. Every
      exception gets an owner and an end date.
checks:
  - q: Give one preventive and one detective control for public S3 buckets.
    a: Preventive is account-level Block Public Access enforced by SCP. Detective is a Config rule or Access Analyzer finding for public buckets.
  - q: What is shifting a control left?
    a: Checking for the problem earlier, such as scanning infrastructure code in a pull request, before anything is deployed.
boss:
  questions:
    - ideas: [stop-or-notice, choose-by-legitimacy]
      q: Compare preventive and detective guardrails, and say how you choose between them for a given risk.
      rubric:
        - Preventive controls block the action and leave no exposure window
        - Detective controls allow the action and alert or remediate, leaving a window but not blocking work
        - Use prevention where the action is never legitimate or the impact is severe and immediate
        - Use detection where legitimate exceptions exist or context is needed, ideally with fast automated remediation
      followups:
        - Give an example of a risk where a preventive control would do more harm than good.
    - ideas: [many-places-to-check, pipeline-can-be-skipped]
      q: Where in the delivery lifecycle can a control be enforced, and what are the strengths of each point?
      rubric:
        - In the developer's editor or pull request through infrastructure code scanning, which is cheapest and fastest feedback
        - In the pipeline as a gate before deployment
        - At the cloud API through SCPs and other preventive policies, which also covers changes made outside the pipeline
        - After deployment through detective rules and remediation, which catches drift and everything else
      followups:
        - Why can you not rely on pipeline checks alone?
    - ideas: [exceptions-teach]
      q: Engineers are bypassing a guardrail by asking for exceptions every week. What does that tell you and what do you do?
      rubric:
        - The control may be too broad or mismatched to how teams legitimately work
        - Look at the exception data to find the common legitimate case
        - Offer a paved road that meets the need safely, or refine the control with conditions
        - Keep an exception process that is time-limited, recorded and reviewed
      followups:
        - How do you tell a control that is too strict from a team that is cutting corners?
    - ideas: [try-before-enforcing, choose-by-legitimacy]
      q: >-
        Tomorrow you could switch on a policy that denies creating anything outside two approved Regions, in all 40 accounts.
        How do you find out what it would break, and how do you roll it out?
      rubric:
        - Search CloudTrail for calls to other Regions, by account and identity
        - Global services such as IAM send their calls to one particular Region, so they need an exception
        - Start with the sandbox or one unit, tell people beforehand, and have a quick way back
        - Move on to production last, and watch for refused calls after each step
      followups:
        - What does this rule protect you from, in plain words?
    - ideas: [pipeline-can-be-skipped, many-places-to-check, stop-or-notice]
      q: >-
        All infrastructure is code, and every pull request is scanned for open security groups. Yet an auditor finds three open
        ones in production. Give possible explanations, and say what you would add.
      rubric:
        - Someone changed them by hand in the console or with a key, outside the pipeline
        - They are older than the scan, or are in code that is not scanned
        - The scan only warned, or somebody had switched the finding off
        - Add a check on what really exists, such as a Config rule with repair, and limit who can change production by hand
      followups:
        - Which of these would you be able to tell apart from CloudTrail?
    - move: repair
      ideas: [stop-or-notice, try-before-enforcing]
      q: >-
        This service control policy applies to the workload accounts. It should keep work in eu-west-1 without breaking IAM,
        which answers from us-east-1, and nobody should be able to stop the audit trail. Right now it does neither properly. Fix it.
      policy: identity
      exhibit:
        title: Service control policy, workloads
        language: json
        text: |
          {
            "Version": "2012-10-17",
            "Statement": [
              {
                "Sid": "Everything",
                "Effect": "Allow",
                "Action": "*",
                "Resource": "*"
              },
              {
                "Sid": "OneRegion",
                "Effect": "Deny",
                "Action": "*",
                "Resource": "*",
                "Condition": {
                  "StringNotEquals": { "aws:RequestedRegion": "eu-west-1" }
                }
              },
              {
                "Sid": "KeepTheTrail",
                "Effect": "Deny",
                "Action": "cloudtrail:DeleteTrail",
                "Resource": "*"
              }
            ]
          }
      requests:
        - what: A team starts a server in eu-west-1
          must: allow
          action: ec2:RunInstances
          resource: arn:aws:ec2:eu-west-1:111122223333:instance/*
          context: {"aws:RequestedRegion": eu-west-1}
        - what: A pipeline creates a role, and IAM answers from us-east-1
          must: allow
          action: iam:CreateRole
          resource: arn:aws:iam::111122223333:role/bookings-api
          context: {"aws:RequestedRegion": us-east-1}
        - what: An attacker starts servers in a Region nobody watches
          must: deny
          action: ec2:RunInstances
          resource: arn:aws:ec2:ap-southeast-1:111122223333:instance/*
          context: {"aws:RequestedRegion": ap-southeast-1}
        - what: Somebody deletes the audit trail
          must: deny
          action: cloudtrail:DeleteTrail
          resource: arn:aws:cloudtrail:eu-west-1:111122223333:trail/audit
          context: {"aws:RequestedRegion": eu-west-1}
        - what: Somebody stops the audit trail without deleting it
          must: deny
          action: cloudtrail:StopLogging
          resource: arn:aws:cloudtrail:eu-west-1:111122223333:trail/audit
          context: {"aws:RequestedRegion": eu-west-1}
      solution: |
        {
          "Version": "2012-10-17",
          "Statement": [
            {
              "Sid": "Everything",
              "Effect": "Allow",
              "Action": "*",
              "Resource": "*"
            },
            {
              "Sid": "OneRegion",
              "Effect": "Deny",
              "NotAction": "iam:*",
              "Resource": "*",
              "Condition": {
                "StringNotEquals": { "aws:RequestedRegion": "eu-west-1" }
              }
            },
            {
              "Sid": "KeepTheTrail",
              "Effect": "Deny",
              "Action": ["cloudtrail:DeleteTrail", "cloudtrail:StopLogging"],
              "Resource": "*"
            }
          ]
        }
---
## Two kinds

A **guardrail** is a rule that holds for everybody, without anyone having to remember it.

| | Preventive | Detective |
|---|---|---|
| What happens | The action is refused | The action succeeds, and someone is told |
| Gap | None | From the change until the fix |
| Exceptions | Hard | Easy |
| When it goes wrong | Blocks real work | Is ignored |
| Example | A policy that denies turning off logs | A rule that flags an unencrypted disk |

## Choosing

Ask two questions.

**Does anyone ever have a good reason to do this?** Nobody needs to stop the audit trail in a workload account, so refuse it. Opening a port to the internet is sometimes right, so notice it and check.

**How bad is the gap?** A public bucket with patient data is found by strangers within hours, so prevent it. A missing tag can wait.

In between there is a third option: detect and **repair at once**. A rule closes an open SSH port within a minute and tells the person who opened it. Try repair on harmless things first. Automatic repair can also break production.

## Where a check can sit

```
editor  →  pull request  →  pipeline  →  cloud API  →  running system
cheap, friendly, easy to skip                 strict, late, hard to avoid
```

| Place | Tool | Strength | Weakness |
|---|---|---|---|
| Editor and pull request | Checkov and other scanners | The author still has it in mind | Only sees what is in code |
| Pipeline | Policy as code, such as OPA | Can refuse to deploy | Only sees what goes through it |
| Cloud API | SCPs, RCPs, declarative policies | Applies to everyone | Coarse, and the error message is unfriendly |
| Afterwards | Config, Security Hub | Sees what is really there | Late |

You need at least one early and one late. The early one teaches. The late one catches the console change at midnight, the old stack nobody deploys any more, and the attacker with a stolen key. None of them opened a pull request.

## Policies above the account

| Type | Limits | Note |
|---|---|---|
| Service control policy (SCP) | What your identities may do | Applies to member accounts, their root users included |
| Resource control policy (RCP) | Who may use your resources, strangers included | Covers a growing list of services, with S3, KMS and SQS among them |
| Declarative policy | How a service is set | Holds even when the service adds new API calls |

None of these gives permissions. They set the outer limit, and IAM decides inside it. SCPs and RCPs do not apply to the management account, or to the service-linked roles that AWS services use.

Good first rules:

- Nobody leaves the organization.
- Nobody stops the trail, GuardDuty or Config.
- Nobody uses Regions you do not work in.
- Nobody turns off Block Public Access.
- Nobody creates IAM users, except in named cases.

The Region rule has a trap. **Global services** such as IAM answer from a single Region, often us-east-1. Deny that Region for everything and you break IAM everywhere. Leave those services out with `NotAction`.

## Rolling one out

A guardrail that breaks production will be removed, and the next ten will be fought.

1. **Search the logs** for who did this in the last 90 days. Those are the people you would stop.
2. **Talk to them.** Some have a good reason you did not know about.
3. **Try it** on a sandbox, then on one unit.
4. **Announce it**, with the date, the reason, and what to do instead.
5. **Widen it**, with production last, and watch for refusals.
6. **Keep a way back** that takes minutes.

When you refuse something, say why and what to do. A bare `AccessDenied` costs somebody an afternoon.

## Exceptions

There will be some. A healthy exception has a **reason**, an **owner**, an **end date** and a **record**. It covers one rule for one place.

When the same exception is asked for every week, look at the rule and not at the people. Twenty teams needing public files means you should offer a safe way to publish files. A secure way that is also the easy way needs no enforcement. That is a **paved road**.

Is a rule too strict, or is a team cutting corners? Look at what they are trying to do. If the goal is sensible and there is no other way to reach it, change the rule.

## In a review

1. Which three things must never happen here, and what stops each one?
2. What would a change made by hand in the console get past?
3. How many exceptions have no end date?
4. When was a guardrail last removed because it did more harm than good? "Never" is a warning sign.
