---
title: Landing zones
level: architect
needs: [detection.logging-architecture]
summary: |
  A landing zone is the pre-built, secure baseline that every new account starts from. It
  includes the organization's OU structure, identity through federation, centralised logging,
  network connectivity, and guardrails, all applied automatically when an account is created.
  AWS Control Tower is the managed way to build one. The design choices are how to slice
  accounts, what the baseline must contain, and how much freedom teams get inside it.
resources:
  - {title: "Organizing your AWS environment using multiple accounts", url: "https://docs.aws.amazon.com/whitepapers/latest/organizing-your-aws-environment/organizing-your-aws-environment.html", type: paper, source: AWS}
  - {title: "What is AWS Control Tower", url: "https://docs.aws.amazon.com/controltower/latest/userguide/what-is-control-tower.html", type: doc, source: AWS}
  - {title: "AWS Security Reference Architecture", url: "https://docs.aws.amazon.com/prescriptive-guidance/latest/security-reference-architecture/", type: doc, source: AWS}
opener: >-
  Your company has one AWS account, and every team works in it. A new team asks to join. You can add them, or
  give them an account of their own. What would each choice cost you later?
ideas:
  - id: account-is-the-wall
    title: Why more accounts help
    idea: >-
      An account is the strongest wall AWS offers. A mistake or a break-in in one stays there unless you built a
      door. Walls inside an account depend on every policy being right.
  - id: where-to-cut
    title: Where to draw the lines
    idea: >-
      Production apart from the rest, sensitive data apart from the rest, and one owner per account. More than
      that costs effort, and fewer accounts mean mistakes travel further.
  - id: born-secure
    title: What a new account starts with
    idea: >-
      Everything that must never be forgotten: login through single sign-on, logging, detection, guardrails, and
      an access path for responders. If it is automatic, nobody can skip it.
  - id: group-by-rules
    title: What organizational units are for
    idea: >-
      They group accounts that need the same rules, not accounts of the same department. Production has strict
      rules wherever it sits in the company chart.
  - id: keep-the-top-empty
    title: The account that owns the rest
    idea: >-
      The management account is not limited by service control policies and can reach everything. Run nothing in
      it, let almost nobody in, and hand daily work to delegated accounts.
  - id: bring-in-the-old
    title: Joining accounts that already exist
    idea: >-
      Look first, watch second, block last. Turn on logging everywhere, find the owners, and add blocking rules
      one at a time once you know what they would break.
checks:
  - q: What is a landing zone?
    a: A standard multi-account environment with identity, logging, networking and guardrails already set up, from which new accounts are created.
  - q: Why create accounts through automation instead of by hand?
    a: So every account gets the same secure baseline, with no step forgotten, and so creating an account is cheap enough that teams do not share them.
boss:
  questions:
    - ideas: [born-secure]
      q: What belongs in the baseline of every new account in a landing zone?
      rubric:
        - Federated access through permission sets, with no IAM users
        - Enrolment in the organization trail, Config and GuardDuty, reporting to the security accounts
        - Guardrails from the OU, plus account-level settings such as S3 Block Public Access and default encryption
        - Standard networking or none, and required roles for security response and automation
      followups:
        - How do you keep existing accounts in line when the baseline changes?
    - ideas: [where-to-cut, account-is-the-wall]
      q: By what criteria would you decide where account boundaries go?
      rubric:
        - Environment, separating production from non-production
        - Data sensitivity and compliance scope, to keep regulated workloads isolated and audits small
        - Team or workload ownership, so blast radius and cost follow responsibility
        - Balanced against operational overhead, shared services and cross-account complexity
      followups:
        - When is an account per microservice too far?
    - ideas: [bring-in-the-old]
      q: A company already has sixty unmanaged accounts. How do you bring them into a landing zone?
      rubric:
        - Inventory accounts, owners, and what runs where before changing anything
        - Bring accounts into the organization and apply detective controls and logging first
        - Introduce preventive guardrails gradually, testing for breakage
        - Prioritise by risk, and plan migration of workloads out of accounts that cannot be fixed in place
      followups:
        - Which guardrail would you apply to all sixty on day one, accepting some risk of breakage?
    - ideas: [keep-the-top-empty, account-is-the-wall]
      q: >-
        For historical reasons, a company's oldest application still runs in the account that owns the organization. The team says
        moving it would take three months. Make the case for moving it, and say what you would do until then.
      rubric:
        - Service control policies do not apply to that account, so none of the guardrails protect it
        - A break-in through the application could lead to control over every account in the organization
        - Until then, separate and narrow the application's roles, limit who can enter, and alert on any use of organization functions
        - Creating a new organization and moving the other accounts is an alternative worth comparing
      followups:
        - Which of its permissions would you check first?
    - ideas: [group-by-rules, where-to-cut]
      q: >-
        Someone proposes one organizational unit per department: sales, product, finance. Another person proposes production,
        development and sandbox. Which do you support, and what would each do to your guardrails?
      rubric:
        - Units exist to apply rules to accounts that need the same rules
        - Every department has production and experiments, so departmental units would mix strict and loose needs
        - Grouping by environment or sensitivity lets one policy fit the whole unit
        - Departments change often, and ownership and cost can be tracked with tags or account names
      followups:
        - Where does an account that handles card payments go?
    - move: spot
      ideas: [born-secure, keep-the-top-empty, where-to-cut]
      q: >-
        This is the checklist for setting up a new workload account. Mark the steps that leave the new account weaker than it
        should be.
      exhibit:
        title: New account checklist
        language: text
        text: |
          1. The team asks for an account in the portal and names an owner.
          2. Automation creates it in the unit for its environment.
          3. The organization trail and GuardDuty cover it from the first minute.
          4. An IAM user with administrator rights is made for the team lead.
          5. S3 Block Public Access is on for the whole account.
          6. The default VPC is removed in every Region.
          7. The account is moved out of its unit if a guardrail gets in the way.
          8. A read-only role for incident responders is created.
          9. The root password is mailed to the owner for emergencies.
          10. Budget alerts go to the owner.
      problems:
        - find: '4. An IAM user with administrator rights is made for the team lead.'
          why: >-
            This is a permanent password and key with full rights, outside single sign-on. The team should sign in through
            federation, with a role that fits their work.
        - find: '7. The account is moved out of its unit if a guardrail gets in the way.'
          why: >-
            Moving it removes every guardrail and not just the awkward one. Use an exception for that one rule, with an owner
            and an end date.
        - find: '9. The root password is mailed to the owner for emergencies.'
          why: >-
            Root is the most powerful login there is, and a mailbox is a poor safe. Member accounts can go without root
            credentials, with the few root tasks done centrally.
---
## Why many accounts

One account is easy at the start. As the company grows, everyone can see everything, one team's limit stops another, and one mistake reaches production.

An account is the strongest separation AWS has. Nothing crosses unless both sides allow it. Inside a single account you can also separate teams, with tags, conditions and boundaries, and it then depends on every one of those policies being right for ever.

## A shape that works

```
Organization
├── Security        log archive · security tooling
├── Infrastructure  network · shared services · deployment
├── Workloads
│   ├── Production      bookings-prod · payments-prod
│   └── Non-production  bookings-dev · payments-dev
├── Sandbox         one per engineer or team, disposable
└── Suspended       accounts being closed
```

**Organizational units** (OUs) group accounts that need the **same rules**. That is why they follow environment and sensitivity, and not the company chart. Sales and product both have production systems, and production is what needs the strict rules.

You do not need all of these on the first day. Security, Workloads and Sandbox are a good start.

## Where to draw lines

Give something its own account when:

- it is **production** and its neighbours are not,
- its **data** is more sensitive, or an auditor cares about it, since a small account means a small audit,
- it has a **different owner**, so that access, cost and blame are clear.

Stop when the walls cost more than they give. An account for each microservice means hundreds of connections across accounts, and those are policies you can get wrong too. One account per application and environment is a common middle.

## The management account

One account owns the organization. It is special in two ways:

- **Service control policies do not limit it.**
- It can create accounts and policies, and reach into all the others.

So run nothing there. Let a handful of people in, with strong login, and alert on every use. Hand the daily work to other accounts through **delegated administration**: the security tooling account runs GuardDuty and Security Hub, and another account may run identity.

## The landing zone

A **landing zone** is the prepared ground on which accounts are built. The point is that a new account is secure **before** anybody uses it.

| Part | In every new account |
|---|---|
| Login | Single sign-on roles. No IAM users |
| Root | No password or keys in member accounts. The few root tasks are done centrally |
| Logs | Covered by the organization trail, and by Config |
| Detection | GuardDuty and Security Hub, reporting to the tooling account |
| Defaults | Block Public Access, encrypted disks, IMDSv2, no default VPC |
| Rules | Those of its OU |
| Response | A role that responders can use |
| Money | An owner and a budget alert |

**AWS Control Tower** builds this for you and adds an account factory. You can also build it with your own infrastructure code. Control Tower is quicker to start with. Your own code bends more easily, and you maintain it.

Whichever you choose, treat it as a product. It has versions, users and support. When the baseline changes, old accounts must get the change too, or in two years you will have five generations of "standard".

Make creating an account quick. If it takes three weeks, teams will share, and your walls are gone.

## Accounts that already exist

Most companies start with a mess. Take it in this order:

1. **Look.** List every account, who owns it, and what runs there. Ask finance, because old accounts turn up on credit cards.
2. **Watch.** Bring them into the organization. Turn on logging and detection. That breaks nothing.
3. **Fix what is burning.** Public data, root without MFA, old administrator keys.
4. **Block, slowly.** Add preventive rules one at a time. Before each, look in the logs for who would have been refused.
5. **Move or close.** Some accounts are too tangled to fix. Plan to move what matters and close the rest.

Before an account joins, remember that the organization's rules will apply to it from that moment. Put it first into an OU with few rules.

## In a review

1. What runs in the management account? It should be nothing.
2. How long does it take to get a new account, and what is in it on the first day?
3. If the development account were taken over, what could the attacker reach in production?
4. Which accounts have an owner who has left the company?
