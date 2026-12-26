---
title: AWS accounts and SCPs
level: intermediate
needs: [foundations.shared-responsibility]
summary: |
  An AWS account is the strongest isolation boundary AWS offers. Resources and identities in one
  account cannot touch another unless access is granted explicitly. AWS Organizations groups
  accounts into organizational units, and service control policies (SCPs) set the maximum
  permissions anyone in those accounts can have. SCPs never grant access. They are guardrails that
  hold even against an account administrator, which makes them the main preventive control at scale.
resources:
  - {title: "Service control policies", url: "https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html", type: doc, source: AWS}
  - {title: "Organizing your AWS environment using multiple accounts", url: "https://docs.aws.amazon.com/whitepapers/latest/organizing-your-aws-environment/organizing-your-aws-environment.html", type: paper, source: AWS}
  - {title: "Root user best practices", url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/root-user-best-practices.html", type: doc, source: AWS}
  - {title: "Example SCPs", url: "https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps_examples.html", type: doc, source: AWS}
opener: >-
  A company runs production and every developer experiment in a single AWS account. A developer's administrator
  key is stolen. What can the attacker reach, and what arrangement would have limited it?
ideas:
  - id: account-is-the-wall
    title: The strongest wall AWS gives you
    idea: >-
      Nothing in one account can touch another unless access is granted explicitly. An account therefore limits
      how far a mistake or a stolen credential can spread.
  - id: organize-by-guardrail
    title: How to arrange many accounts
    idea: >-
      Organizations groups accounts into units that share the same rules. Production, experiments and security
      tooling belong in different units because they need different limits.
  - id: scp-is-a-ceiling
    title: A rule that never says yes
    idea: >-
      An SCP sets the most that anyone in the accounts beneath it can do. It grants nothing. A request needs
      both room under every SCP above it and an allow from its own policies.
  - id: binds-admins
    title: Who cannot get around an SCP
    idea: >-
      SCPs limit even an account's administrators and its root user. They do not limit the management account,
      so that account should run nothing and have very few users.
  - id: worth-denying
    title: What to forbid everywhere
    idea: >-
      Deny what no workload ever needs and an attacker wants: turning off logging, leaving the organization,
      using unused regions, undoing public access blocks, creating long-lived keys.
  - id: roll-out-slowly
    title: How a guardrail can cause an outage
    idea: >-
      A new deny takes effect at once for everyone beneath it. Try it on a sandbox unit, check the logs for what
      it would have blocked, then widen it in stages.
checks:
  - q: Does an SCP grant permissions?
    a: >-
      No. It only limits. A principal needs an allow from an identity or resource policy and the action
      must also be allowed by every SCP above its account.
  - q: Which account is not affected by SCPs?
    a: The organization's management account. That is a reason to run no workloads there.
  - q: Why use separate accounts for production and development?
    a: >-
      Blast radius. A mistake or compromise in development cannot reach production resources or data,
      and each account can have its own guardrails, limits and billing.
boss:
  questions:
    - ideas: [account-is-the-wall]
      q: Why is the AWS account, and not the VPC or the IAM policy, described as the strongest isolation boundary?
      rubric:
        - Nothing in one account can access another account's resources by default
        - Cross-account access needs an explicit grant on both sides
        - A policy mistake or a compromised administrator inside one account is contained to that account
        - Accounts also separate service quotas and billing, so one workload cannot exhaust another's limits
      followups:
        - What is the cost of having many accounts, and how is it managed?
    - ideas: [scp-is-a-ceiling, binds-admins]
      q: Explain what an SCP is and how it combines with a user's IAM policy.
      rubric:
        - An SCP is an organization policy attached to the root, an OU or an account that limits the maximum available permissions
        - It does not grant permissions on its own
        - A request needs to be allowed by both the SCPs and an IAM policy, and an explicit deny in either blocks it
        - SCPs apply to all principals in member accounts including the account root user, but not to the management account
      followups:
        - Would you write SCPs as an allow list or a deny list, and why?
    - ideas: [worth-denying, roll-out-slowly]
      q: Give three SCP guardrails you would apply to every workload account and say what each one prevents.
      rubric:
        - Names a first sensible guardrail, such as denying CloudTrail or GuardDuty being disabled
        - Names a second, such as denying use of unapproved regions or denying leaving the organization
        - Names a third, such as denying root user actions, denying disabling of S3 Block Public Access, or denying IAM user and access key creation
        - Explains the attack or mistake each one stops
      followups:
        - How do you roll out a new deny SCP without breaking production?
    - ideas: [organize-by-guardrail, binds-admins]
      q: >-
        A startup has five accounts, all directly under the organization's root, and runs its main application in
        the management account because that one came first. What would you change, and why?
      rubric:
        - Move the application out of the management account, because SCPs do not apply there
        - The management account can administer every other account, so it should hold no workloads and have very few users
        - Group accounts into organizational units by the guardrails they need, such as production, non-production, sandbox and security
        - Give logs and security tools their own accounts, so someone who takes over a workload cannot erase the evidence
      followups:
        - Which change would you make first, and what could go wrong during it?
---
## The account as a boundary

An AWS account is a container for resources and identities. By default nothing in account A can see or touch anything in account B. Access across accounts needs an explicit grant on the resource side and an explicit permission on the caller's side.

That makes the account the unit of **blast radius**. If an administrator's credentials in a development account are stolen, production is still behind a wall the attacker has to get over separately.

Accounts also separate:

- **Quotas.** One runaway workload cannot exhaust another's limits.
- **Billing.** Cost is attributable.
- **Guardrails.** Production can be locked down harder than a sandbox.

## AWS Organizations

Organizations groups accounts into a tree.

```
Root
├── Security OU
│   ├── Log archive account
│   └── Security tooling account
├── Workloads OU
│   ├── Prod OU
│   │   └── payments-prod
│   └── Non-prod OU
│       └── payments-dev
└── Sandbox OU
```

The account that created the organization is the **management account**. It pays the bill and can administer every member account. Keep it empty of workloads and give very few people access to it.

## Service control policies

An SCP is a policy attached to the root, an OU or an account. It defines the **maximum** permissions for every principal in the accounts beneath it.

Three rules to remember:

1. **SCPs never grant.** A principal still needs an allow from an IAM policy.
2. **Effective permission is the intersection.** The action must be allowed by the SCPs at every level above the account *and* by the principal's own policies. An explicit deny anywhere wins.
3. **They bind the account's own administrators and its root user**, but not the management account and not service-linked roles.

An example that stops anyone turning off the audit trail:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "ProtectCloudTrail",
    "Effect": "Deny",
    "Action": ["cloudtrail:StopLogging", "cloudtrail:DeleteTrail", "cloudtrail:UpdateTrail"],
    "Resource": "*"
  }]
}
```

## Allow lists and deny lists

- A **deny list** keeps the default `FullAWSAccess` SCP and adds denies for specific things. It is easier to operate and is the common starting point.
- An **allow list** removes `FullAWSAccess` and lists the services that may be used. It is tighter and needs maintenance every time a team adopts a service.

Most organizations use deny lists broadly and allow lists for specific, sensitive OUs.

## Guardrails worth having everywhere

- Deny disabling CloudTrail, Config and GuardDuty.
- Deny leaving the organization.
- Deny regions you do not operate in.
- Deny changes to account-level S3 Block Public Access.
- Deny creation of IAM users and access keys where federation is in place.
- Deny actions by the member account root user.

Organizations also offers resource control policies (RCPs), which cap what resource-based policies in your accounts can grant, for example to stop a bucket being shared outside the organization.

## The root user

Every account has a root user that IAM policies cannot restrict. Give it a strong unique password and MFA, create no access keys for it, and do not use it for daily work. In an organization you can centrally manage root access for member accounts and remove their root credentials altogether.

## Rolling out a guardrail safely

A deny SCP can break production in one click. Test it first on a sandbox OU, check CloudTrail for the actions it would have denied, then move it up the tree in stages.
