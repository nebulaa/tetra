---
title: Federation and SSO
level: intermediate
needs: [iam.roles-and-sts]
summary: |
  People and pipelines should not have IAM users. People sign in through an identity provider,
  with MFA enforced there, and receive a short-lived role session in the account they need. AWS
  IAM Identity Center does this across an organization using permission sets. Pipelines exchange
  an OIDC token for a role session. The result is one place to add and remove access, no
  long-lived keys, and an audit trail that names a person.
sheets: [Multifactor_Authentication_Cheat_Sheet.md, Authentication_Cheat_Sheet.md]
opener: >-
  A company gives every engineer an IAM user in each of its twenty AWS accounts. One of them resigns today.
  What has to happen, and what is likely to be missed?
ideas:
  - id: one-place-for-identity
    title: Where people's access should live
    idea: >-
      People belong in one identity provider, and AWS trusts what it says. Adding, moving or removing someone happens once
      there, instead of being hunted down in every account.
  - id: sign-in-becomes-session
    title: What a sign-in turns into
    idea: >-
      AWS exchanges the provider's signed statement for a role session that expires. Nothing permanent exists in AWS. A
      session already open keeps working until it ends, so sensitive access should have short sessions.
  - id: permission-sets
    title: Giving the right access to the right group
    idea: >-
      A permission set is a template that becomes a role in each account it is assigned to. You assign it to a group on an
      account, so someone can be read-only in production and more powerful in development.
  - id: pipelines-federate-too
    title: Signing in without a stored secret
    idea: >-
      A pipeline can present a signed token about the job it is running and receive a short-lived role session. No access
      key has to be stored in the CI system.
  - id: check-the-subject
    title: Which pipeline is really asking
    idea: >-
      The CI platform signs tokens for everyone who uses it. The trust policy must check the subject, naming the
      repository and the branch or environment, or any repository on that platform could assume the role.
  - id: break-glass
    title: When the sign-in system is down
    idea: >-
      Federation is a dependency, so keep a very small number of emergency identities outside it, strongly protected,
      tested, and wired to an alert that fires whenever one is used.
resources:
  - {title: "What is IAM Identity Center", url: "https://docs.aws.amazon.com/singlesignon/latest/userguide/what-is.html", type: doc, source: AWS}
  - {title: "Identity providers and federation", url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers.html", type: doc, source: AWS}
  - {title: "Configuring OpenID Connect in Amazon Web Services", url: "https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws", type: doc, source: GitHub}
  - {title: "Root user best practices", url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/root-user-best-practices.html", type: doc, source: AWS}
checks:
  - q: What is a permission set in IAM Identity Center?
    a: >-
      A template of permissions that Identity Center deploys as a role into each account it is assigned
      to. Users or groups are assigned a permission set on an account and get a session of that role.
  - q: What happens to a person's AWS access when they are disabled in the identity provider?
    a: >-
      They can no longer sign in to get new sessions. Existing sessions run until they expire, which is
      why session durations should be short for sensitive access.
  - q: How does a CI pipeline get AWS credentials without a stored secret?
    a: >-
      The CI platform issues a signed OIDC token describing the job. The pipeline calls
      AssumeRoleWithWebIdentity, and the role's trust policy accepts tokens from that provider with matching claims.
boss:
  questions:
    - ideas: [one-place-for-identity, sign-in-becomes-session]
      q: Why is federated access with roles better than giving each engineer an IAM user?
      rubric:
        - Credentials are short-lived sessions instead of long-lived passwords and access keys
        - Access is managed in one place, so joiners, movers and leavers are handled in the identity provider
        - MFA and sign-in policy are enforced centrally at the identity provider
        - CloudTrail records the person's identity on the role session for audit
      followups:
        - What do you keep for the case where the identity provider itself is down?
    - ideas: [pipelines-federate-too, check-the-subject]
      q: >-
        A GitHub Actions workflow assumes an AWS role using OIDC. What must the role's trust policy check,
        and what goes wrong if it does not?
      rubric:
        - The federated principal is the GitHub OIDC provider registered in the account
        - It checks the audience claim
        - It checks the sub claim to restrict to the specific organization, repository and ideally branch or environment
        - Without the sub restriction any repository on GitHub could assume the role
      followups:
        - Why restrict to a branch or environment and not just the repository?
    - ideas: [permission-sets, break-glass]
      q: >-
        Design human access to a twenty-account AWS organization for developers, on-call engineers and a
        small security team.
      rubric:
        - A single identity source connected to IAM Identity Center, with groups mapped to permission sets per account
        - Different permission sets by role and environment, such as read-only in production by default for developers
        - Elevated or break-glass access that is time-limited, approved or at least alerted and logged
        - MFA enforced, session durations set appropriately, root users locked down, and no IAM users
      followups:
        - How would on-call get write access to production at three in the morning without a standing admin role?
    - ideas: [sign-in-becomes-session, one-place-for-identity]
      q: >-
        An engineer is dismissed at noon and their account in the identity provider is disabled at once. At
        half past twelve, their AWS session changes a security group. How is that possible, and what should change?
      rubric:
        - Disabling the account stops new sign-ins, but role credentials already issued keep working until they expire
        - The remaining exposure is as long as the session, so sensitive permission sets should have short sessions
        - Leaving in a hurry needs a step that revokes active sessions, not only disabling the account
        - Session revocation works by denying requests from sessions issued before a given time
      followups:
        - What is the cost of making every session fifteen minutes long?
    - ideas: [check-the-subject]
      q: >-
        A role's OIDC trust policy checks the audience and requires the subject to match repo:example-org/
        followed by a star. The team says it is locked down to their company. What can still go wrong?
      rubric:
        - Any repository in the organization can assume the role, not only the one that deploys
        - So can any branch or pull request workflow in those repositories that is able to request a token
        - Anyone who can create a repository, or push a workflow to an existing one, therefore reaches the role without review
        - Match the exact repository and a protected branch or environment instead
      followups:
        - What does a protected environment add that a branch name does not?
    - ideas: [break-glass, permission-sets]
      q: >-
        The identity provider goes down in the middle of a production incident. Describe what you would want
        to be already in place, and how you would keep that arrangement from becoming a weakness.
      rubric:
        - A very small number of emergency identities that do not depend on the identity provider
        - They are strongly protected, with hardware MFA and credentials stored offline under shared control
        - Any use raises an alert at once and is logged and reviewed afterwards
        - They are tested on a schedule, so they work on the day and people know the procedure
      followups:
        - Why not simply give the on-call team permanent administrator access as a fallback?
---
## The problem with IAM users

Each IAM user is one more long-lived password and usually one or more access keys. They pile up, they outlive the person, and they turn up in dotfiles and CI variables. Multiply by twenty accounts and offboarding becomes a search.

## Federation

In a federated setup, identity lives in one **identity provider** (IdP): Okta, Entra ID, Google Workspace, or Identity Center's own directory. AWS trusts assertions from the IdP and issues a role session.

1. The person signs in to the IdP, which enforces MFA and device or location policy.
2. The IdP produces a signed assertion (SAML or OIDC).
3. AWS STS exchanges it for temporary credentials for a role.
4. The session expires. Nothing permanent exists in AWS.

## IAM Identity Center

Identity Center is the AWS service that runs this across an organization.

- **Identity source.** Its own directory, or an external IdP synced with SCIM.
- **Permission sets.** Templates of policies. Assigning one to a group on an account creates a role in that account.
- **Assignments.** Group × permission set × account. `payments-devs` get `ReadOnly` on `payments-prod` and `PowerUser` on `payments-dev`.
- **Access portal and CLI.** People choose an account and role, and `aws sso login` gives the CLI short-lived credentials.

One change in the IdP, removing someone from a group, removes their access to every account.

## Designing permission sets

- Default to **read-only in production**. Most production work is looking.
- Separate **environments**, not just job titles.
- Keep **administrator** rare, and consider making it time-limited: requested, approved, granted for an hour, and logged.
- Set **session duration** by sensitivity. Eight hours for read-only is reasonable; one hour for admin is better.
- Carry **attributes** from the IdP as session tags if you use attribute-based access control.

## Break glass

Federation adds a dependency. If the IdP is down during an incident, nobody can sign in. Keep a small number of break-glass identities: strong credentials, hardware MFA, stored offline, excluded from nothing in logging, and wired to an alert that fires on any use. Test them on a schedule.

## The root user

Root sits outside all of this. Use a mailbox the team controls, a strong unique password, hardware MFA, and no access keys. In an organization, centrally manage root access and remove member-account root credentials so there is nothing to steal.

## Workload federation

Pipelines and external workloads follow the same pattern with OIDC.

```json
{
  "Effect": "Allow",
  "Principal": { "Federated": "arn:aws:iam::111122223333:oidc-provider/token.actions.githubusercontent.com" },
  "Action": "sts:AssumeRoleWithWebIdentity",
  "Condition": {
    "StringEquals": {
      "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
      "token.actions.githubusercontent.com:sub": "repo:example-org/payments:environment:production"
    }
  }
}
```

The `sub` condition is the control. Without it, any workflow in any repository on the platform can present a valid token and assume your role. Restricting to a branch or a protected environment matters too, because otherwise a workflow run from any feature branch, before anyone has reviewed it, gets production credentials.

Inside AWS, workloads use roles directly. Outside AWS, on-premises servers can use IAM Roles Anywhere with certificates instead of access keys.

## What you get

- No long-lived human credentials in AWS.
- MFA enforced once, everywhere.
- Offboarding in one place.
- CloudTrail entries that name the person behind each role session.
