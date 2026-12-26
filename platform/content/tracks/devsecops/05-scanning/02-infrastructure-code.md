---
title: IaC scanning
level: intermediate
needs: [scanning.kinds-of-scanning]
summary: |
  When servers, networks and permissions are written as code, mistakes can be found before they are real. Check the files and, better, the plan of what will change. Protect the state file, which often contains secrets, and
  the job that may apply changes. Then watch for changes that someone makes by hand.
sheets: [Infrastructure_as_Code_Security_Cheat_Sheet.md, CI_CD_Security_Cheat_Sheet.md]
resources:
  - {title: "Manage sensitive data in Terraform", url: "https://developer.hashicorp.com/terraform/language/manage-sensitive-data", type: doc, source: HashiCorp}
  - {title: "Checkov, checks infrastructure code", url: "https://www.checkov.io/", type: tool, source: Prisma Cloud}
  - {title: "Trivy, checks images and infrastructure code", url: "https://trivy.dev/", type: tool, source: Aqua Security}
opener: >-
  Somebody opens a database to the whole internet with one line of text. In the old days, that took a form and three days. What did we lose, and what can we now do that was impossible before?
ideas:
  - id: mistakes-as-text
    title: The great advantage
    idea: >-
      A dangerous setting is now a line in a pull request. It can be seen, discussed and refused before it becomes real.
  - id: plan-shows-truth
    title: What to check
    idea: >-
      The files show what somebody wrote. The plan shows what will change, with all values filled in and modules resolved. Check both, and decide on the plan.
  - id: state-has-secrets
    title: The file everyone forgets
    idea: >-
      Terraform's state records what exists, often with passwords in plain text. Whoever may read it has those. Store it encrypted, with few readers, and keep secrets out of it.
  - id: apply-is-powerful
    title: Who may change the infrastructure
    idea: >-
      The job that applies has great rights, and even a plan can run code from providers. So nothing from an unreviewed pull request runs with strong credentials.
  - id: drift
    title: When reality and code part
    idea: >-
      Somebody changes something by hand, in a hurry. The code still says the old, safe thing, and every check is green. Compare regularly, and tell someone.
checks:
  - q: What does "terraform plan" show?
    a: What would be created, changed and deleted if the code were applied now, compared with what exists.
  - q: What is drift?
    a: The difference between what the code describes and what really exists, usually because somebody changed something by hand.
boss:
  questions:
    - ideas: [mistakes-as-text, plan-shows-truth]
      q: >-
        A check of the files is green, and after applying, a storage bucket is public all the same. Give two explanations, and say what you would check in future.
      rubric:
        - The value came from a variable or a module, and the tool could not see it in the file
        - Another setting outside this code has an effect, or somebody changed it by hand
        - Checks the plan as well, where the values are filled in
        - Has a limit in the account itself that refuses public storage, whatever the code says
      followups:
        - The plan has 400 lines. Who reads this?
    - ideas: [state-has-secrets]
      q: >-
        The state file is stored in a bucket that all 80 engineers can read, "so that everybody can work". What is the problem, and what do you change?
      rubric:
        - The state often holds passwords and keys in plain text, so 80 people have them
        - It also shows an attacker how everything is built
        - Only the pipeline and very few people can read it, encrypted, with older versions kept
        - Secrets go to a secrets manager and are not passed through the code
        - Replaces the secrets that have been in it so far
      followups:
        - An engineer needs to know the address of a server. How, without the state?
    - ideas: [apply-is-powerful]
      q: >-
        For each pull request, a pipeline shows the plan as a comment. It uses the same administrator role as the later change. Explain the risk and a better way.
      rubric:
        - The code in the pull request has not been reviewed and can bring providers or data sources that run programs
        - So whoever opens a pull request can act as administrator
        - The plan gets a role that may only read, and nothing for pull requests from outside
        - Applying happens after the merge, in a protected environment with its own role
      followups:
        - Reading rights are harmless, are they not?
    - ideas: [drift, mistakes-as-text]
      q: >-
        At three at night, an engineer opened a port by hand to save the service. Two weeks later, the port is still open. How should this have worked, and how do you find other cases?
      rubric:
        - Changing it by hand in an emergency is all right if it is recorded and others hear about it
        - Afterwards the change goes into the code or is undone, with a ticket that somebody owns
        - A daily comparison between code and reality reports differences
        - Normally few people have the right to change things by hand
      followups:
        - The daily comparison shows 60 differences. Where do you begin?
    - move: spot
      ideas: [mistakes-as-text, state-has-secrets, plan-shows-truth]
      q: >-
        This pull request sets up storage and a database for bookings. Mark the lines you would not let through.
      exhibit:
        title: infra/bookings.tf
        language: hcl
        text: |
          resource "aws_s3_bucket" "exports" {
            bucket = "bookings-exports"
          }

          resource "aws_s3_bucket_public_access_block" "exports" {
            bucket                  = aws_s3_bucket.exports.id
            block_public_acls       = true
            block_public_policy     = true
            ignore_public_acls      = true
            restrict_public_buckets = true
          }

          resource "aws_db_instance" "bookings" {
            engine              = "postgres"
            instance_class      = "db.t4g.medium"
            allocated_storage   = 50
            username            = "bookings"
            password            = "Winter-in-Berlin-26"
            storage_encrypted   = true
            publicly_accessible = false
          }

          resource "aws_security_group_rule" "db_in" {
            type              = "ingress"
            from_port         = 5432
            to_port           = 5432
            protocol          = "tcp"
            cidr_blocks       = ["0.0.0.0/0"]
            security_group_id = var.db_security_group
          }
      problems:
        - find: 'password            = "Winter-in-Berlin-26"'
          why: >-
            The password is now in the repository's history and in the state. Let the database service create and keep it in a secrets manager.
        - find: 'cidr_blocks       = ["0.0.0.0/0"]'
          why: >-
            Any address may connect to the database port. At the moment only another setting prevents it. Name the application's security group instead.
    - ideas: [apply-is-powerful, drift, plan-shows-truth]
      q: >-
        Design the way of a change to the infrastructure, from the pull request to reality. Say at each step which checks run, with which rights, and who has to agree.
      rubric:
        - In the pull request, quick checks of the files without any credentials
        - A plan with a reading role, for colleagues only, and a check of the plan
        - Review by an owner, with special attention to permissions and networks
        - Applying after the merge, exactly the plan that was reviewed, in a protected environment
        - A regular comparison with reality afterwards
      followups:
        - Between review and applying, somebody else has changed something. What happens?
---

## One line

```hcl
cidr_blocks = ["0.0.0.0/0"]
```

With this line, a database is open to the whole world. There is no form to fill in and nobody to ask. That is the danger of **infrastructure as code**.

And the advantage is the same line. It is **text in a pull request**. A tool can find it in seconds. A colleague can ask about it. All this happens before the database is open. No form ever achieved that.

## Files or plan?

| | Checks the files | Checks the plan |
|---|---|---|
| Sees | What somebody wrote | What will really change |
| Values from variables and modules | Often unknown | Filled in |
| Needs access to the cloud | No | Yes, reading |
| Speed | Seconds | Minutes |

```bash
terraform plan -out=change.plan
terraform show -json change.plan > plan.json     # a tool checks this
```

Use both. The files on each change, because it is quick and needs no credentials. The plan before deciding, because it is closer to the truth.

Look first at **permissions**, **networks**, **public access**, and everything that is **deleted**.

A tool with 1,000 rules reports 1,000 things. Begin with the ten that would really hurt you.

## The state file

Terraform writes down what it has created. This **state** often includes passwords in plain text, as does a saved plan. Whoever can read the state does not need to break into the database.

- Store it **encrypted**, with very few readers.
- Keep secrets **out**. Let the cloud create the password and store it in a secrets manager. Newer Terraform versions have **ephemeral** values and **write-only** arguments, which are not saved in state or plan.
- Never put it in the repository.

## Who may apply

The job that applies changes can build, open and delete everything. So:

1. Only **after the merge**, only from the main branch, with an approval.
2. With a **role for this part** of the infrastructure, and not one for all.
3. It applies **exactly the plan** that was reviewed.

And the plan itself? It sounds harmless, as it changes nothing. But it loads providers, and some data sources run a program. A pull request can bring both. So a plan for unreviewed code gets a role that **may only read**, and pull requests from outside get none at all.

## By hand, only this once

At three at night, somebody opens a port in the console to save the service. That can be right. Then everyone goes to bed.

Now the code says "closed", and reality says "open". Every check is green, since the checks read the code. This is **drift**.

- Compare regularly. A plan without changes must be empty.
- Report differences to somebody who knows the system.
- Put it into the code, or undo it. Both are fine. Forgetting is not.

The strongest protection is **in the account itself**. A limit there that refuses public storage works for code, for clicks, and at three at night.

## In a review

1. Are both the files and the plan checked?
2. Who can read the state, and what does it contain?
3. With which rights does the plan for an unreviewed change run?
4. Is exactly what was reviewed applied?
5. When did somebody last compare code and reality?
