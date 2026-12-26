---
title: IAM policy evaluation
level: intermediate
needs: [foundations.accounts-and-scps]
summary: |
  Every AWS API call is a request by a principal to perform an action on a resource. AWS denies
  it by default and allows it only if policies say so. An explicit deny in any policy always
  wins. After that, the request must pass every layer that applies: organization policies,
  resource-based policies, identity-based policies, permissions boundaries and session policies.
  Reading a policy means reading Effect, Principal, Action, Resource and Condition, and knowing
  which layer you are looking at.
opener: >-
  A new engineer gets a role with no policies attached at all. They try to list the S3 buckets in the
  account. What do you think happens, and why?
ideas:
  - id: default-deny
    title: What happens when no policy says anything
    idea: Every request starts denied. Nothing is allowed until some policy explicitly allows it, so silence means no.
  - id: explicit-deny-wins
    title: What happens when policies disagree
    idea: A matching Deny in any policy that applies ends the matter. No number of allows, in any other policy, can overrule it.
  - id: two-kinds-of-allow
    title: Where a yes can come from
    idea: >-
      Only identity-based and resource-based policies can grant access. One is attached to the caller and says what it
      may do. The other is attached to the resource and names who may use it, including callers in other accounts.
  - id: caps-never-grant
    title: Policies that can only take away
    idea: >-
      Permissions boundaries, session policies, SCPs and RCPs set a ceiling. A request must fit under every ceiling
      that applies and still needs an allow from somewhere else, because a ceiling grants nothing by itself.
  - id: cross-account-needs-both
    title: What changes across two accounts
    idea: >-
      Within one account an allow on either side can be enough. Across accounts both sides must say yes. The resource's
      account must grant access and the caller's account must allow its own identity to make the call.
  - id: conditions-narrow
    title: Making a broad policy safe
    idea: >-
      Conditions limit an allow by facts about the request, such as the caller's organization, the network path or MFA.
      A wildcard principal without a condition means anyone at all.
resources:
  - {title: "Policy evaluation logic", url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html", type: doc, source: AWS}
  - {title: "Security best practices in IAM", url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html", type: doc, source: AWS}
  - {title: "Become an IAM Policy Master in 60 Minutes or Less (re:Invent)", url: "https://www.youtube.com/watch?v=YQsK4MtsELU", type: video, source: AWS}
  - {title: "IAM policy simulator", url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_testing-policies.html", type: tool, source: AWS}
  - {title: "Permissions boundaries", url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_boundaries.html", type: doc, source: AWS}
checks:
  - q: A role has an allow for s3:GetObject and the bucket policy has an explicit deny for that role. What happens?
    a: The request is denied. An explicit deny in any applicable policy overrides every allow.
  - q: What is the difference between an identity-based policy and a resource-based policy?
    a: >-
      An identity-based policy is attached to a user or role and says what that identity can do. A
      resource-based policy is attached to a resource, such as a bucket or key, and names the principals
      that can act on it, including principals in other accounts.
  - q: What does a permissions boundary do?
    a: >-
      It sets the maximum permissions an identity-based policy can grant to a user or role. It grants
      nothing itself. The effective permissions are the intersection of the boundary and the identity policies.
boss:
  questions:
    - ideas: [default-deny, explicit-deny-wins, caps-never-grant]
      q: Walk through how AWS decides whether to allow a request within a single account.
      rubric:
        - Starts from an implicit deny, so nothing is allowed without an explicit allow
        - An explicit deny in any applicable policy ends evaluation with a deny
        - Organization SCPs or RCPs must allow the action if the account is in an organization
        - An allow must come from an identity-based or resource-based policy, and any permissions boundary or session policy must also allow it
      followups:
        - In the same account, is an allow in the resource policy alone ever enough?
    - ideas: [cross-account-needs-both, two-kinds-of-allow]
      q: How does evaluation differ when the principal and the resource are in different accounts?
      rubric:
        - Both accounts must allow the request
        - The resource's account must grant access through a resource-based policy or a role the caller assumes
        - The caller's account must also grant the action through an identity-based policy
        - Either side's explicit deny or missing allow results in a deny
      followups:
        - Which services do not support resource-based policies, and what do you do for cross-account access there?
    - ideas: [conditions-narrow, two-kinds-of-allow]
      q: >-
        Read this statement aloud and tell me what is risky about it. Effect Allow, Principal star, Action
        s3 GetObject, Resource arn aws s3 reports-bucket slash star, with no Condition.
      rubric:
        - Principal star with no condition means anyone, including unauthenticated callers
        - It makes every object in the bucket publicly readable
        - A fix is to name specific principals or add conditions such as aws PrincipalOrgID or a source VPC endpoint
        - Account-level Block Public Access would have overridden this policy
      followups:
        - What condition would limit this to principals in your own organization?
    - ideas: [caps-never-grant, default-deny]
      q: >-
        A team's account sits under an SCP that allows s3 star. A new role in that account has no policies
        attached, and the team says it should reach S3 because the SCP allows it. What do you tell them?
      rubric:
        - The role is denied, because nothing has granted it access to S3
        - An SCP sets the most that principals in the account can be allowed and never grants anything itself
        - The role needs an allow from an identity-based policy, or from a resource-based policy on the bucket
        - That allow then works only because the SCP also permits it, so both are needed
      followups:
        - Name another policy type that behaves the same way as an SCP here.
    - ideas: [explicit-deny-wins, conditions-narrow]
      q: >-
        A bucket policy denies every request that does not come through your VPC endpoint. An administrator
        with full S3 permissions opens the bucket in the console from their laptop. What happens, and how
        would you let a specific administrator in without opening the bucket to everyone?
      rubric:
        - The request is denied, because it did not come through the endpoint and so matches the deny
        - The administrator's own allow does not matter, because an explicit deny overrides any allow
        - Adding another allow cannot fix it; the deny statement itself has to stop matching that administrator
        - The deny gets a narrow exception, such as a condition on that role's ARN, while everyone else stays denied
      followups:
        - What is the danger of writing a deny like this with a mistake in the condition?
    - ideas: [cross-account-needs-both, two-kinds-of-allow]
      q: >-
        An analytics role in account A must read a bucket in account B. Account B has added a bucket policy
        naming the role, and the role still gets AccessDenied. The objects are encrypted with a customer
        managed KMS key. Give the likely causes and how you would confirm which one it is.
      rubric:
        - The role in account A may have no identity-based policy allowing the S3 action, and across accounts both sides must allow it
        - The KMS key policy in account B must let the role decrypt, and the role's own policy must allow it too
        - A deny or a missing allow in an SCP, permissions boundary or session policy could also block it
        - Read the error message and the CloudTrail event, which usually name the denied action and the type of policy responsible
      followups:
        - Could account B avoid relying on account A's policies by offering a role to assume instead?
    - move: spot
      ideas: [two-kinds-of-allow, conditions-narrow]
      q: >-
        This bucket policy is meant to do three things: let the reporting role read reports, let one partner upload to
        the incoming folder, and refuse requests that do not use TLS. Block Public Access is off. Mark what is wrong.
      exhibit:
        title: Bucket policy for example-reports
        language: json
        text: |
          {
            "Version": "2012-10-17",
            "Statement": [
              {
                "Sid": "ReportingRead",
                "Effect": "Allow",
                "Principal": { "AWS": "arn:aws:iam::111122223333:role/reporting" },
                "Action": "s3:GetObject",
                "Resource": "arn:aws:s3:::example-reports/*"
              },
              {
                "Sid": "PartnerUpload",
                "Effect": "Allow",
                "Principal": "*",
                "Action": "s3:PutObject",
                "Resource": "arn:aws:s3:::example-reports/incoming/*"
              },
              {
                "Sid": "TlsOnly",
                "Effect": "Allow",
                "Principal": { "AWS": "*" },
                "Action": "s3:*",
                "Resource": "arn:aws:s3:::example-reports/*",
                "Condition": { "Bool": { "aws:SecureTransport": "true" } }
              }
            ]
          }
      problems:
        - find: '"Principal": "*",'
          why: >-
            PartnerUpload names everyone and has no condition, so anyone on the internet can upload. It should name the
            partner's role.
        - find: |-
            "Sid": "TlsOnly",
                  "Effect": "Allow",
                  "Principal": { "AWS": "*" },
                  "Action": "s3:*",
                  "Resource": "arn:aws:s3:::example-reports/*",
                  "Condition": { "Bool": { "aws:SecureTransport": "true" } }
          why: >-
            TlsOnly is an Allow, so it gives everyone full access to the objects over TLS and refuses nothing. It should
            be a Deny that matches when aws:SecureTransport is false.
    - move: spot
      ideas: [explicit-deny-wins, default-deny]
      q: >-
        This identity policy is attached to a developer role. It should give full use of the bookings table and let
        developers read logs, and it must stop them deleting audit records. Mark what is wrong.
      exhibit:
        title: Identity policy on the developer role
        language: json
        text: |
          {
            "Version": "2012-10-17",
            "Statement": [
              {
                "Sid": "OrdersTable",
                "Effect": "Allow",
                "Action": "dynamodb:*",
                "Resource": "arn:aws:dynamodb:eu-west-1:111122223333:table/bookings"
              },
              {
                "Sid": "ReadLogs",
                "Effect": "Allow",
                "NotAction": "iam:*",
                "Resource": "*"
              },
              {
                "Sid": "KeepAuditRecords",
                "Effect": "Deny",
                "Action": ["s3:DeleteObject", "s3:DeleteObjectVersion"],
                "Resource": "arn:aws:s3:::example-audit"
              }
            ]
          }
      problems:
        - find: '"NotAction": "iam:*",'
          why: >-
            NotAction with Allow grants every action in AWS except IAM ones, which is far more than reading logs. It should
            list the log actions the role needs.
        - find: '"Resource": "arn:aws:s3:::example-audit"'
          why: >-
            The deny names the bucket, but deleting an object is an action on the object. Without /* at the end it matches
            nothing, and the allow above lets developers delete audit records.
---
## The request

Every call to AWS is a request with four parts that matter for authorization:

- **Principal.** Who is calling: an IAM user, a role session, an AWS service, or the root user.
- **Action.** The API operation, such as `s3:GetObject`.
- **Resource.** What it acts on, identified by an ARN.
- **Context.** Facts about the request: source IP, whether MFA was used, the VPC endpoint it came through, tags, time.

## Anatomy of a statement

```json
{
  "Effect": "Allow",
  "Action": ["s3:GetObject", "s3:ListBucket"],
  "Resource": ["arn:aws:s3:::reports-bucket", "arn:aws:s3:::reports-bucket/*"],
  "Condition": { "Bool": { "aws:SecureTransport": "true" } }
}
```

A resource-based policy adds a `Principal` element, because it has to say *who*. An identity-based policy does not, because the identity is whatever it is attached to.

## The policy types

| Type | Attached to | Grants? | Purpose |
|---|---|---|---|
| Identity-based | User, group, role | Yes | What this identity can do |
| Resource-based | Bucket, key, queue, role trust, and others | Yes | Who can act on this resource, including other accounts |
| Permissions boundary | User or role | No | Cap on what identity policies can grant |
| Session policy | A role session | No | Cap for one session |
| SCP | Organization root, OU, account | No | Cap for all principals in member accounts |
| RCP | Organization root, OU, account | No | Cap on what resource policies in member accounts can grant |

Only the first two grant anything. The rest can only take away.

## Evaluation in one account

1. **Default deny.** Start from no.
2. **Explicit deny.** If any applicable policy has a matching `Deny`, the answer is no and evaluation stops.
3. **Organization policies.** If SCPs or RCPs apply, they must allow the action.
4. **Resource-based policy.** If it allows the principal, that can be sufficient on its own within the same account.
5. **Identity-based policy.** Otherwise an identity policy must allow it.
6. **Permissions boundary.** If one is set, it must also allow it.
7. **Session policy.** If one was passed, it must also allow it.

If nothing produced an allow, the implicit deny stands.

Two exceptions are worth knowing. A role's **trust policy** must always explicitly allow the caller, and a **KMS key policy** must give access to the account or the principal before IAM policies on that key have any effect.

## Across accounts

When the caller and the resource are in different accounts, **both** accounts must say yes. The resource account grants access with a resource-based policy (or a role to assume). The caller's account grants the action with an identity policy. An allow on only one side is a deny.

## Conditions do the real work

Least privilege at scale comes from conditions more than from long action lists. A few global keys carry most designs:

- `aws:PrincipalOrgID`: the caller belongs to your organization.
- `aws:SourceVpce` and `aws:SourceVpc`: the request came through your VPC endpoint.
- `aws:SourceArn` and `aws:SourceAccount`: which resource an AWS service is acting on behalf of.
- `aws:MultiFactorAuthPresent`: the session used MFA.
- `aws:PrincipalTag` and `aws:ResourceTag`: attribute-based access control.
- `aws:SecureTransport`: the request used TLS.

## Debugging AccessDenied

Work down the layers in order: an explicit deny somewhere, an SCP, a missing allow, a boundary, a session policy, and then service-specific policies such as a KMS key policy or an S3 bucket policy. The error message usually names the policy type that caused the denial. The policy simulator and CloudTrail's `errorCode` and `errorMessage` fields confirm it.

## Common mistakes

- `"Action": "*"` or `"Resource": "*"` where a specific list was possible.
- `"Principal": "*"` on a resource policy without a restricting condition.
- `NotAction` with `Allow`, which grants everything except a short list, including services that do not exist yet.
- Assuming a permissions boundary or SCP grants access. They never do.
