---
title: Privilege escalation and least privilege
level: advanced
needs: [iam.roles-and-sts]
summary: |
  In AWS, permission to change IAM is permission to become anything. A principal that can attach
  policies, create policy versions, edit trust policies, or pass a powerful role to a new resource
  can raise its own access to administrator. Defending against this means treating those
  permissions as admin-equivalent, scoping iam:PassRole, capping delegated administrators with
  permissions boundaries and SCPs, and shrinking permissions over time using what was actually used.
opener: >-
  A developer's role can do only two things. It can create Lambda functions, and it can attach any existing role to
  them. No admin rights anywhere. Would you worry about it?
ideas:
  - id: iam-write-is-admin
    title: Permission to change permissions
    idea: >-
      Anyone who can edit policies, attach them, or rewrite who may assume a role can give themselves anything. Write
      access to IAM should be treated as administrator access, whatever the rest of the policy says.
  - id: passrole
    title: Borrowing a stronger role
    idea: >-
      PassRole lets a principal hand a role to a service. If they can also create something that runs their code, that
      code runs with the stronger role. They never need permission to assume the role themselves.
  - id: change-what-runs
    title: Escalating without touching IAM
    idea: >-
      Changing the code or start-up script of something that already runs with a powerful role gives you that role's
      access. No IAM permission is used, so a review of IAM permissions alone misses it.
  - id: scope-passrole
    title: Fixing it without breaking the work
    idea: >-
      Name the exact roles that may be passed and the one service that may receive them. The developer can still deploy,
      and there is no stronger role left to borrow.
  - id: boundaries-for-delegation
    title: Letting teams create roles safely
    idea: >-
      Allow role creation only when the new role carries a set permissions boundary, and forbid removing or editing that
      boundary. Teams can then grant whatever they like and the result can never exceed the ceiling.
  - id: shrink-over-time
    title: Getting to least privilege
    idea: >-
      Least privilege is reached by measuring what is really used and removing the rest, again and again. Spend the effort
      where a mistake would do the most damage, because tight policies cost time and cause outages when wrong.
resources:
  - {title: "AWS IAM privilege escalation methods and mitigation", url: "https://rhinosecuritylabs.com/aws/aws-privilege-escalation-methods-mitigation/", type: doc, source: Rhino Security Labs}
  - {title: "IAM Vulnerable, a lab of 31 escalation paths", url: "https://github.com/BishopFox/iam-vulnerable", type: lab, source: Bishop Fox}
  - {title: "IAM Access Analyzer", url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/what-is-access-analyzer.html", type: doc, source: AWS}
  - {title: "Granting a user permissions to pass a role to an AWS service", url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use_passrole.html", type: doc, source: AWS}
  - {title: "Permissions boundaries", url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_boundaries.html", type: doc, source: AWS}
  - {title: "Hacking the Cloud, IAM privilege escalation", url: "https://hackingthe.cloud/aws/exploitation/iam_privilege_escalation/", type: doc, source: Hacking the Cloud}
checks:
  - q: Why is iam:PassRole with Resource star dangerous?
    a: >-
      Combined with permission to create a resource such as a Lambda function or EC2 instance, it lets
      the principal attach any role in the account to something they control and then act with that role's permissions.
  - q: Name two IAM permissions that are equivalent to administrator on their own.
    a: >-
      Examples are iam:AttachUserPolicy or iam:AttachRolePolicy, iam:PutUserPolicy or iam:PutRolePolicy,
      iam:CreatePolicyVersion, iam:UpdateAssumeRolePolicy, and iam:CreateAccessKey on other users.
  - q: How does a permissions boundary stop a delegated admin from escalating?
    a: >-
      You allow them to create roles only if they attach a specific boundary. Any role they create is
      then capped by that boundary, so it can never have more than the boundary permits.
boss:
  questions:
    - ideas: [passrole, scope-passrole]
      q: >-
        A developer role can call iam PassRole on any role and lambda CreateFunction and InvokeFunction.
        Explain how that becomes administrator access and how you would fix the policy.
      rubric:
        - The developer creates a Lambda function and passes a more privileged existing role as its execution role
        - Invoking the function runs code with that role's permissions, so they can do anything that role can
        - Fix by restricting iam PassRole to specific role ARNs
        - Add the iam PassedToService condition so the role can only be passed to the intended service
      followups:
        - Does the developer need permission to assume the powerful role for this to work?
    - ideas: [iam-write-is-admin]
      q: Name three different IAM privilege escalation techniques and the single permission that enables each.
      rubric:
        - A first valid technique with its permission, such as iam CreatePolicyVersion to rewrite a policy attached to yourself
        - A second, such as iam AttachUserPolicy or AttachRolePolicy to attach AdministratorAccess
        - A third, such as iam UpdateAssumeRolePolicy to let yourself assume a powerful role, or iam CreateAccessKey for another user
        - Recognises that these are all write permissions on IAM itself
      followups:
        - How would you detect one of these being used?
    - ideas: [boundaries-for-delegation]
      q: >-
        Platform engineering wants application teams to create their own IAM roles without the security
        team in the loop. How do you allow that without creating an escalation path?
      rubric:
        - Use a permissions boundary that defines the maximum any team-created role can have
        - Allow role creation and policy attachment only when the request sets that boundary, using the iam PermissionsBoundary condition
        - Deny the teams the ability to remove or change the boundary or edit the boundary policy itself
        - Add supporting controls such as naming or path restrictions, SCPs, and scoped PassRole
      followups:
        - What is the difference between what the boundary does and what an SCP does here?
    - ideas: [change-what-runs]
      q: >-
        A support role has no IAM permissions at all, but it can update the code of existing Lambda
        functions. One of those functions runs with a role that manages customer data. What is the risk, and
        why might a review have missed it?
      rubric:
        - The support role can replace the function's code with its own, which then runs as the function's role
        - That gives it access to everything the function's role can reach, including the customer data
        - A review looking only for IAM permissions sees nothing, because no IAM action is involved
        - Limit who can update code on functions with powerful roles, for example by deploying only through a reviewed pipeline
      followups:
        - Which similar permission on EC2 would worry you for the same reason?
    - ideas: [shrink-over-time, scope-passrole]
      q: >-
        You inherit an account where a deployment role has allowed everything on every resource for three
        years. How do you reduce it without stopping deployments?
      rubric:
        - Measure what it really uses first, with last-accessed information or a policy generated from CloudTrail activity
        - Remove unused services and actions in steps, starting where a mistake or theft would do the most damage
        - Keep rare but needed actions in mind, because activity from a short window misses things such as yearly tasks or disaster recovery
        - Restrict PassRole and other IAM write actions early, because they undo every other limit
        - Test and watch for AccessDenied after each step, with a quick way back
      followups:
        - How do you stop it from growing again?
    - ideas: [iam-write-is-admin, boundaries-for-delegation]
      q: >-
        An audit finds a contractor whose only unusual permission is creating new versions of customer managed
        policies. The contractor says this is harmless because they cannot attach policies to anyone. Are they right?
      rubric:
        - No. A new version can grant anything, and it can be set as the default when it is created
        - It takes effect for every identity the policy is already attached to, so nothing needs attaching
        - If the policy is attached to the contractor, they can make themselves an administrator
        - Remove the permission or limit it to specific policies that are not attached to them or to anything sensitive
      followups:
        - Which CloudTrail event would show that this had been abused?
    - move: repair
      ideas: [passrole, scope-passrole]
      q: >-
        Developers deploy the bookings service with this policy. Its functions run with roles whose ARNs start with
        arn:aws:iam::111122223333:role/app/bookings-. Today a developer can become an administrator. Fix the policy without
        breaking deployments.
      policy: identity
      exhibit:
        title: Identity policy on the developer role
        language: json
        text: |
          {
            "Version": "2012-10-17",
            "Statement": [
              {
                "Sid": "DeployFunctions",
                "Effect": "Allow",
                "Action": ["lambda:CreateFunction", "lambda:UpdateFunctionCode", "lambda:InvokeFunction"],
                "Resource": "arn:aws:lambda:eu-west-1:111122223333:function:bookings-*"
              },
              {
                "Sid": "GiveFunctionsTheirRole",
                "Effect": "Allow",
                "Action": "iam:PassRole",
                "Resource": "*"
              }
            ]
          }
      requests:
        - what: A developer creates the function bookings-api
          must: allow
          action: lambda:CreateFunction
          resource: arn:aws:lambda:eu-west-1:111122223333:function:bookings-api
        - what: A developer gives a Lambda function the role app/bookings-api
          must: allow
          action: iam:PassRole
          resource: arn:aws:iam::111122223333:role/app/bookings-api
          context: {"iam:PassedToService": lambda.amazonaws.com}
        - what: A developer gives a Lambda function the role app/bookings-worker
          must: allow
          action: iam:PassRole
          resource: arn:aws:iam::111122223333:role/app/bookings-worker
          context: {"iam:PassedToService": lambda.amazonaws.com}
        - what: A developer gives a Lambda function the administrator role
          must: deny
          action: iam:PassRole
          resource: arn:aws:iam::111122223333:role/administrator
          context: {"iam:PassedToService": lambda.amazonaws.com}
        - what: A developer gives a Lambda function another team's role, app/billing-export
          must: deny
          action: iam:PassRole
          resource: arn:aws:iam::111122223333:role/app/billing-export
          context: {"iam:PassedToService": lambda.amazonaws.com}
        - what: A developer starts an EC2 instance with the role app/bookings-api
          must: deny
          action: iam:PassRole
          resource: arn:aws:iam::111122223333:role/app/bookings-api
          context: {"iam:PassedToService": ec2.amazonaws.com}
      solution: |
        {
          "Version": "2012-10-17",
          "Statement": [
            {
              "Sid": "DeployFunctions",
              "Effect": "Allow",
              "Action": ["lambda:CreateFunction", "lambda:UpdateFunctionCode", "lambda:InvokeFunction"],
              "Resource": "arn:aws:lambda:eu-west-1:111122223333:function:bookings-*"
            },
            {
              "Sid": "GiveFunctionsTheirRole",
              "Effect": "Allow",
              "Action": "iam:PassRole",
              "Resource": "arn:aws:iam::111122223333:role/app/bookings-*",
              "Condition": { "StringEquals": { "iam:PassedToService": "lambda.amazonaws.com" } }
            }
          ]
        }
---
## IAM write access is admin access

Least privilege reviews often focus on data permissions and overlook the permissions that can **change permissions**. If a principal can edit what it is allowed to do, its current policy is only a suggestion.

## Escalation paths

**Direct edits to yourself or others**

| Permission | What it allows |
|---|---|
| `iam:AttachUserPolicy`, `iam:AttachRolePolicy`, `iam:AttachGroupPolicy` | Attach `AdministratorAccess` to an identity you control |
| `iam:PutUserPolicy`, `iam:PutRolePolicy` | Write an inline policy granting anything |
| `iam:CreatePolicyVersion` | Add a new default version of a policy already attached to you |
| `iam:AddUserToGroup` | Join a more privileged group |
| `iam:CreateAccessKey`, `iam:CreateLoginProfile`, `iam:UpdateLoginProfile` | Obtain credentials for a more privileged user |
| `iam:UpdateAssumeRolePolicy` | Rewrite a role's trust policy so you can assume it |

**Passing a role to something you control**

`iam:PassRole` lets a principal hand a role to an AWS service. Paired with permission to create a compute resource, it turns any passable role into your own:

- `iam:PassRole` + `lambda:CreateFunction` + `lambda:InvokeFunction`
- `iam:PassRole` + `ec2:RunInstances`
- `iam:PassRole` + `cloudformation:CreateStack`
- `iam:PassRole` + `glue:CreateDevEndpoint`, `ecs:RunTask`, `codebuild:CreateProject`, and others

The principal never needs `sts:AssumeRole` on the target role. The service assumes it for them.

**Editing what a role already runs**

`lambda:UpdateFunctionCode` on a function with a powerful execution role, or the ability to modify an instance's user data, gives code execution as that role without touching IAM at all.

## Fixing PassRole

```json
{
  "Effect": "Allow",
  "Action": "iam:PassRole",
  "Resource": "arn:aws:iam::111122223333:role/app/bookings-*",
  "Condition": { "StringEquals": { "iam:PassedToService": "lambda.amazonaws.com" } }
}
```

Name the roles. Name the service. A wildcard here is the single most common escalation finding.

## Permissions boundaries for delegation

Teams need to create roles. Letting them do it freely is an escalation path; routing every role through the security team does not scale. A **permissions boundary** resolves it:

1. Write a boundary policy that describes the most any application role may have.
2. Allow teams to create roles and attach policies **only if** the request sets that boundary:

```json
"Condition": { "StringEquals": { "iam:PermissionsBoundary": "arn:aws:iam::111122223333:policy/app-boundary" } }
```

3. Deny them `iam:DeleteRolePermissionsBoundary`, `iam:PutRolePermissionsBoundary` with any other value, and any edit to the boundary policy itself.

Now a team can grant a role anything it likes, and the role still cannot exceed the boundary.

## Other layers

- **SCPs** deny the most dangerous IAM actions outside a small set of pipeline or break-glass roles.
- **Paths and naming.** Put team-created roles under a path and scope permissions to that path.
- **Detection.** Alert on `CreatePolicyVersion`, `Attach*Policy`, `Put*Policy`, `UpdateAssumeRolePolicy`, `CreateAccessKey` and `PassRole` from unexpected principals in CloudTrail.

## Getting to least privilege

Least privilege is reached by iteration, not written correctly on day one.

1. **Start from a reasonable scope**, not from `*`. Managed policies for job functions are a starting point only.
2. **Measure what is used.** IAM's last-accessed data and Access Analyzer's unused-access findings show services and actions a role never called.
3. **Generate from activity.** Access Analyzer can draft a policy from a role's CloudTrail history.
4. **Validate.** Access Analyzer policy validation and custom policy checks flag overly broad or risky statements before deployment, and fit into CI.
5. **Repeat.** Permissions drift upwards unless someone removes them.

## Trade-off to be honest about

Tight policies cost engineering time and cause outages when they are wrong. Spend the effort where the blast radius is largest: production data, IAM itself, and anything reachable from the internet. A sandbox account with a hard SCP ceiling does not need the same polish.
