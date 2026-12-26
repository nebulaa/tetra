---
title: Roles and cross-account access
level: intermediate
needs: [iam.policy-evaluation]
summary: |
  A role is an identity with permissions and no long-term credentials. A principal assumes it
  through STS and receives temporary credentials that expire. Two policies define a role. The
  trust policy says who may assume it and the permissions policy says what the session can do.
  Roles are how workloads, people and other accounts should get access, because short-lived
  credentials limit the damage of a leak. Trust policies need care, since a loose one hands your
  permissions to someone else.
opener: >-
  An application on an EC2 server needs to read files from S3. One engineer suggests putting an access key in
  the application's config file. What could go wrong with that?
ideas:
  - id: no-stored-credentials
    title: What a role has instead of a password
    idea: >-
      A role has permissions but no long-term credentials. Whoever assumes it gets temporary credentials that expire,
      so there is nothing lasting to store, leak or forget to rotate.
  - id: two-policies
    title: The two questions every role answers
    idea: >-
      The trust policy says who may become the role. The permissions policy says what the role can then do. A tight
      permissions policy is worth little behind a trust policy that lets the wrong party in.
  - id: how-workloads-get-them
    title: How a server gets its credentials
    idea: >-
      The platform delivers a role's temporary credentials to the workload and refreshes them before they expire. On EC2
      they come from the instance metadata service, so code that can reach that service can read them.
  - id: confused-deputy
    title: Being tricked into using your access for someone else
    idea: >-
      A trusted third party can be asked by another of its customers to act on your account. Requiring an external ID
      unique to you in the trust policy stops it, because the vendor always sends the ID of the customer it is working for.
  - id: trust-the-right-party
    title: How a trust policy goes wrong
    idea: >-
      Trusting a wildcard, a whole account when one role was meant, or any repository on a CI platform hands the role to
      people you did not choose. Name the exact principal and add conditions that tie the request to you.
  - id: revoke-by-time
    title: Stopping credentials that are already stolen
    idea: >-
      A single temporary session cannot be deleted. You deny everything to sessions issued before now, so the stolen ones
      stop working while new ones carry on, and then you close the hole they were stolen through.
resources:
  - {title: "IAM roles", url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html", type: doc, source: AWS}
  - {title: "The confused deputy problem", url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/confused-deputy.html", type: doc, source: AWS}
  - {title: "Temporary security credentials", url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_temp.html", type: doc, source: AWS}
  - {title: "Revoking IAM role temporary security credentials", url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use_revoke-sessions.html", type: doc, source: AWS}
  - {title: "flaws2.cloud, attacker and defender paths", url: "http://flaws2.cloud/", type: lab, source: Scott Piper}
checks:
  - q: What are the two policies that define a role?
    a: The trust policy, which says who can assume the role, and the permissions policy, which says what the role can do.
  - q: Why are temporary credentials safer than access keys on an IAM user?
    a: >-
      They expire on their own, usually within an hour, so a leaked credential has a short useful life,
      and there is nothing long-lived to store, rotate or forget.
  - q: What is an external ID for?
    a: >-
      It is a value a third party must pass when assuming your role. It stops the confused deputy
      problem, where another customer of that third party gets it to act on your account.
boss:
  questions:
    - ideas: [no-stored-credentials, how-workloads-get-them, two-policies]
      q: Explain what happens, step by step, when an application on EC2 calls S3 using an instance role.
      rubric:
        - The instance has an instance profile that associates a role with it
        - The role's trust policy allows the EC2 service to assume it
        - The SDK fetches temporary credentials for the role from the instance metadata service and refreshes them before expiry
        - Requests are signed with those credentials and authorized against the role's permissions policy
      followups:
        - What can an attacker do with those credentials if they steal them, and for how long?
    - ideas: [confused-deputy]
      q: What is the confused deputy problem, and how do you prevent it for a third party and for an AWS service?
      rubric:
        - A more privileged party is tricked into using its access on behalf of someone who should not have it
        - For a third-party account, require a unique external ID condition in the role trust policy
        - For an AWS service principal, use aws SourceArn or aws SourceAccount conditions in the resource or trust policy
        - Without these, another customer of the same vendor or service could cause actions on your resources
      followups:
        - Why does the external ID not need to be secret to be effective?
    - ideas: [revoke-by-time]
      q: >-
        You discover a role's temporary credentials have been stolen. They are valid for another eleven
        hours. What can you do right now?
      rubric:
        - Temporary credentials cannot be deleted individually, so you act on the role
        - Attach a deny policy conditioned on aws TokenIssueTime before now, which is what revoking active sessions does
        - This invalidates existing sessions while new sessions issued afterwards keep working
        - Also find and fix how they were stolen, and review CloudTrail for what the session did
      followups:
        - Why not just delete the role?
    - ideas: [two-policies, trust-the-right-party]
      q: >-
        A reviewer approves a role because its permissions policy allows only reading one bucket. The trust
        policy names the root of a partner's AWS account as the principal. Is the review complete?
      rubric:
        - No, because the trust policy decides who can use those permissions and has to be reviewed as well
        - Naming the account root trusts the whole account, not only its root user
        - The partner's administrators can then let any of their users or roles assume it, without asking you
        - Name the specific role that needs access, and add an external ID when the partner acts for several customers
      followups:
        - When would trusting the whole account be a reasonable choice?
    - ideas: [how-workloads-get-them, no-stored-credentials]
      q: >-
        A web application on EC2 has a flaw that lets an attacker make the server fetch any URL they choose.
        Why does that put the instance's role at risk, and what limits the damage?
      rubric:
        - The instance metadata service hands the role's temporary credentials to anything on the instance that can request them
        - The attacker makes the server fetch them and can then use them from elsewhere until they expire
        - Requiring IMDSv2 helps, because it needs a token obtained with a PUT request, which most such flaws cannot send
        - A narrowly scoped role limits what stolen credentials can do
      followups:
        - How might you notice instance credentials being used from outside your network?
    - ideas: [no-stored-credentials, two-policies]
      q: >-
        A nightly job in account A needs to write reports to account B. A colleague suggests an IAM user in
        B with an access key stored in A. Propose something better and describe each piece it needs.
      rubric:
        - A role in account B that the job assumes, so no long-lived key exists to leak or rotate
        - The trust policy on B's role names the job's role in account A
        - The job's role in A has an identity policy allowing it to assume that role
        - The role in B is permitted only to write to the report location, and the job receives credentials that expire
      followups:
        - The job already runs as a role. What limit applies to the session when one role assumes another?
    - move: repair
      ideas: [trust-the-right-party, confused-deputy, two-policies]
      q: >-
        This role lets a monitoring vendor read your metrics. The vendor works from the role scanner in account
        444455556666 and always sends the external ID wp-7f3a91 when it acts for you. Fix the trust policy so that nobody
        else gets in.
      policy: trust
      exhibit:
        title: Trust policy on the role vendor-monitoring
        language: json
        text: |
          {
            "Version": "2012-10-17",
            "Statement": [
              {
                "Effect": "Allow",
                "Principal": { "AWS": "*" },
                "Action": "sts:AssumeRole",
                "Condition": { "StringLike": { "sts:ExternalId": "*" } }
              }
            ]
          }
      requests:
        - what: The vendor's scanner assumes the role for you
          must: allow
          principal: arn:aws:iam::444455556666:role/scanner
          action: sts:AssumeRole
          context: {"sts:ExternalId": wp-7f3a91}
        - what: The vendor's scanner is tricked by another customer, and sends that customer's external ID
          must: deny
          principal: arn:aws:iam::444455556666:role/scanner
          action: sts:AssumeRole
          context: {"sts:ExternalId": wp-000001}
        - what: A different role in the vendor's account assumes the role with your external ID
          must: deny
          principal: arn:aws:iam::444455556666:role/marketing-site
          action: sts:AssumeRole
          context: {"sts:ExternalId": wp-7f3a91}
        - what: A stranger who has learned your external ID assumes the role from their own account
          must: deny
          principal: arn:aws:iam::777788889999:user/stranger
          action: sts:AssumeRole
          context: {"sts:ExternalId": wp-7f3a91}
      solution: |
        {
          "Version": "2012-10-17",
          "Statement": [
            {
              "Effect": "Allow",
              "Principal": { "AWS": "arn:aws:iam::444455556666:role/scanner" },
              "Action": "sts:AssumeRole",
              "Condition": { "StringEquals": { "sts:ExternalId": "wp-7f3a91" } }
            }
          ]
        }
---
## What a role is

An IAM user has long-term credentials. A **role** has none. It is an identity that some principal *assumes*, and the result is a set of temporary credentials: an access key ID, a secret key and a session token, valid for a limited time.

## Two policies

**Trust policy.** A resource-based policy on the role that says who may assume it.

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": { "Service": "ec2.amazonaws.com" },
    "Action": "sts:AssumeRole"
  }]
}
```

**Permissions policy.** One or more identity-based policies that say what a session of this role can do.

Reviewing a role means reading both. A tightly scoped permissions policy behind a trust policy that lets any principal in another account assume it is not tightly scoped.

## STS

The Security Token Service issues the temporary credentials.

| Call | Used by |
|---|---|
| `AssumeRole` | An AWS principal, in the same or another account |
| `AssumeRoleWithSAML` | A person signing in through a SAML identity provider |
| `AssumeRoleWithWebIdentity` | A workload with an OIDC token: GitHub Actions, Kubernetes service accounts |

Sessions last from 15 minutes up to the role's maximum, 12 hours at most. When one role assumes another (role chaining) the session is limited to one hour.

## Where roles are used

- **Workloads.** EC2 instance profiles, Lambda execution roles, ECS task roles, EKS Pod Identity or IAM roles for service accounts. The platform delivers and rotates the credentials. No keys in code or environment files.
- **People.** Federated sign-in gives a person a role session. No IAM users.
- **Cross-account.** Account A's principal assumes a role in account B. B's trust policy names A, and A's identity policy allows `sts:AssumeRole` on that role.
- **AWS services.** Service roles and service-linked roles let a service act in your account.

## The confused deputy

A deputy is something with access that acts on behalf of others. It is *confused* when it can be tricked into using its access for the wrong party.

**Third parties.** A monitoring vendor assumes a role in every customer's account from the vendor's single AWS account. If your trust policy only names the vendor's account, another customer could give the vendor *your* role ARN and have the vendor read your data for them. The fix is an **external ID**, unique per customer, required in your trust policy:

```json
"Condition": { "StringEquals": { "sts:ExternalId": "a-unique-value-for-this-customer" } }
```

The vendor always sends the ID tied to the customer it is working for, so a request made on behalf of a different customer fails. The vendor should generate the ID; if customers choose it, one customer can pick another's.

**AWS services.** When a service principal such as `sns.amazonaws.com` is allowed to act on your resource, add `aws:SourceArn` or `aws:SourceAccount` so it only does so for *your* resources.

## Common trust policy mistakes

- `"Principal": {"AWS": "*"}` with weak or no conditions.
- Trusting an entire account (`arn:aws:iam::111122223333:root`) when one role was meant. That delegates the decision to every administrator in that account.
- OIDC trust for CI that checks the audience but not the `sub` claim, so any repository on the platform can assume the role.
- No external ID for a third party.

## Stolen temporary credentials

You cannot delete a single session. You act on the role. Revoking sessions attaches a policy that denies everything when `aws:TokenIssueTime` is earlier than now:

```json
{
  "Effect": "Deny",
  "Action": "*",
  "Resource": "*",
  "Condition": { "DateLessThan": { "aws:TokenIssueTime": "2026-01-15T10:30:00Z" } }
}
```

Existing sessions stop working. The workload fetches fresh credentials and carries on. Then find out how they were taken.

## Why not IAM users

An access key on an IAM user never expires, works from anywhere, and tends to be copied into places nobody remembers. Use roles for workloads and federation for people. Where a long-lived key is truly unavoidable, scope it tightly, restrict it by source network, and rotate it.
