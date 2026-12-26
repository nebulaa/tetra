---
title: Cloud threat modeling
level: intermediate
needs: [foundations.shared-responsibility]
summary: |
  A cloud workload has two attack surfaces. The data plane is your application and its network
  paths. The control plane is the cloud API, where anyone holding the right credentials can
  create, expose or delete resources. A cloud threat model therefore starts from identities and
  what they can reach, follows credentials as well as data, and treats every resource policy
  that names another account or the public as a trust boundary.
sheets: [Threat_Modeling_Cheat_Sheet.md, Secure_Cloud_Architecture_Cheat_Sheet.md]
resources:
  - {title: "Threat Composer, a threat modeling tool", url: "https://github.com/awslabs/threat-composer", type: tool, source: AWS Labs}
  - {title: "Cloud matrix, MITRE ATT&CK", url: "https://attack.mitre.org/matrices/enterprise/cloud/", type: doc, source: MITRE}
  - {title: "Hacking the Cloud, an encyclopedia of cloud attack techniques", url: "https://hackingthe.cloud/", type: doc, source: Hacking the Cloud}
  - {title: "CloudGoat, a vulnerable-by-design AWS environment", url: "https://github.com/RhinoSecurityLabs/cloudgoat", type: lab, source: Rhino Security Labs}
  - {title: "Threat Modeling Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html", type: doc, source: OWASP}
opener: >-
  An attacker deletes a company's servers without ever connecting to them. There was no malware, no open port
  and no bug in the application. How might they have done it?
ideas:
  - id: two-planes
    title: The second way in
    idea: >-
      The data plane is your application and its traffic. The control plane is the cloud API that creates,
      changes and deletes resources. A threat model that covers only the first misses how most cloud breaches
      unfold.
  - id: credentials-are-portable
    title: Why location stops mattering
    idea: >-
      Valid credentials work on the cloud API from anywhere. No position in your network is needed, so who holds
      which permission matters as much as what is reachable.
  - id: follow-the-credentials
    title: How one bug becomes a breach
    idea: >-
      The usual path runs from a flaw in an application, to the credentials of the role it runs as, to
      everything that role can reach. At every step ask what stops the next one.
  - id: hidden-boundaries
    title: Boundaries a diagram does not show
    idea: >-
      Role trust policies and resource policies decide who gets in, including other accounts, vendors and the
      public. They are rarely drawn, so look for them on purpose.
  - id: break-the-chain
    title: Where a control does the most good
    idea: >-
      Prefer controls that prevent a step and are enforced centrally, such as an SCP or blocking public access
      for the whole account, over ones that rely on every team getting every resource right.
checks:
  - q: What is the difference between the control plane and the data plane?
    a: >-
      The control plane is the cloud provider's API for managing resources, such as creating an instance
      or changing a bucket policy. The data plane is the traffic to and through the resources themselves,
      such as HTTP requests to your application.
  - q: Why do cloud threat models follow credentials as well as data?
    a: >-
      Because a stolen credential gives API access with whatever permissions it carries. The path from
      an application bug to a role's credentials to the resources that role can reach is the typical breach path.
  - q: Name three ways an attacker commonly gets initial access to a cloud environment.
    a: >-
      Leaked or stolen access keys, a vulnerable public-facing application (for example SSRF reaching the
      instance metadata service), phished console credentials, or a publicly exposed resource.
boss:
  questions:
    - ideas: [two-planes, credentials-are-portable]
      q: >-
        What is the cloud control plane, and why does it change how you threat model compared with a
        traditional data center application?
      rubric:
        - The control plane is the provider API through which resources are created, configured and deleted
        - Credentials with permissions are enough to act on it from anywhere, with no network position needed
        - Identity and permissions therefore become a primary attack surface alongside the network and application
        - The threat model has to include who can change the infrastructure, not only who can reach the application
      followups:
        - Give an example of an attack that never touches your application's network at all.
    - ideas: [follow-the-credentials, break-the-chain]
      q: >-
        A web application on EC2 has an SSRF bug. The instance has a role that can read every S3 bucket
        in the account. Trace the attack path and name a control at each step.
      rubric:
        - The attacker uses SSRF to request the instance metadata service and obtain the role's temporary credentials
        - The attacker uses those credentials from their own machine to call S3 and read data
        - Control at the first step is to fix the SSRF and enforce IMDSv2, which blocks simple SSRF from reaching credentials
        - Control at the second step is least privilege on the role, scoped to the buckets and prefixes the app needs
        - Detection such as GuardDuty flagging instance credentials used from outside AWS, or VPC endpoint and network conditions limiting where credentials work
      followups:
        - If you could fix only one of those steps this week, which and why?
    - ideas: [hidden-boundaries]
      q: >-
        You are handed an architecture diagram for a new service. What do you look for to find its
        trust boundaries in AWS specifically?
      rubric:
        - Anything reachable from the internet, such as load balancers, API gateways, public buckets and public IPs
        - IAM roles and their trust policies, meaning who or what can assume each role
        - Resource-based policies that grant access to other accounts, other services or everyone
        - Account and VPC boundaries, and third-party or cross-account integrations
      followups:
        - Which of those is hardest to see on a normal architecture diagram, and how do you find it?
---
## Two surfaces

A workload in the cloud can be attacked through two different doors.

- The **data plane** is what you would threat model anywhere: the application, its inputs, its network paths, its database.
- The **control plane** is the cloud API. `s3:PutBucketPolicy`, `ec2:AuthorizeSecurityGroupIngress`, `iam:AttachRolePolicy`. A caller with valid credentials and the right permissions can reconfigure your environment from anywhere on the internet.

A threat model that covers only the first door misses how most cloud breaches actually unfold.

## Follow the credentials

In a data center model you follow data across network boundaries. In the cloud you also follow **credentials**, because a credential is a portable key to the control plane.

A very common path:

```
Internet → vulnerable app on EC2 → instance metadata service → role credentials
        → attacker's laptop → AWS API → S3 buckets, secrets, other roles
```

At each arrow ask what stops the next hop. Often the honest answer is "nothing", and that is the finding.

## Trust boundaries in AWS

Look for these on any design:

| Boundary | Where it is defined | Question to ask |
|---|---|---|
| Internet to workload | Load balancers, API Gateway, public IPs, security groups | What is reachable by anyone? |
| Who can become this role | The role's **trust policy** | Which principals, services or accounts can assume it? |
| Who can use this resource | **Resource-based policies** on S3, KMS, SQS, Lambda, and others | Does it name another account, a wildcard principal, or a service without a source condition? |
| Account to account | Organizations structure, cross-account roles | What does a compromise of the less-trusted account reach? |
| You to a vendor | Third-party roles, SaaS integrations | What can the vendor do in your account, and is the role protected against confused deputy? |

Trust policies and resource policies rarely appear on architecture diagrams. IAM Access Analyzer finds resources shared outside your account or organization, which makes it a good starting input.

## STRIDE with cloud examples

- **Spoofing.** Stolen access keys, a role assumable by the wrong principal.
- **Tampering.** An over-permissive role modifies infrastructure or data; unsigned artifacts in a deployment pipeline.
- **Repudiation.** CloudTrail disabled or logs stored where the attacker can delete them.
- **Information disclosure.** Public bucket, public snapshot, secrets in environment variables or user data.
- **Denial of service.** Resource deletion, quota exhaustion, or an attacker running up cost.
- **Elevation of privilege.** IAM privilege escalation such as passing a more powerful role to a new resource.

## Initial access patterns

Public incident reports keep returning to a short list:

1. Long-lived access keys leaked in code, CI logs or developer machines.
2. A vulnerable internet-facing application used to steal role credentials.
3. Phished or reused console credentials without MFA.
4. A resource that was simply public.
5. A compromised third party or CI/CD system with access to the account.

Each one tells you where to put a control: remove long-lived keys, enforce IMDSv2 and least privilege, require MFA through federation, block public access by default, and scope what vendors and pipelines can do.

## Output of a cloud threat model

For each path write down the entry point, the credential or permission that carries the attacker forward, what they reach, and the control that breaks the chain. Prefer controls that are **preventive and enforced centrally** (an SCP, a permissions boundary, account-level Block Public Access) over ones that rely on every team getting every resource right.
