---
title: Secrets management
level: intermediate
needs: [data.kms-encryption]
summary: |
  A secret is anything that grants access, such as a database password, API key or private
  key. Secrets belong in a dedicated store, fetched at runtime by a workload's role, never in
  source code, images or plain configuration. Secrets Manager adds automatic rotation. Better
  still is to remove the secret, by using roles and IAM authentication so there is nothing to
  steal. When a secret leaks, the response is to rotate it, not only to delete the commit.
sheets: [Secrets_Management_Cheat_Sheet.md]
resources:
  - {title: "What is AWS Secrets Manager", url: "https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html", type: doc, source: AWS}
  - {title: "Secrets Management Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html", type: doc, source: OWASP}
  - {title: "gitleaks, a secret scanner", url: "https://github.com/gitleaks/gitleaks", type: tool, source: gitleaks}
opener: >-
  A developer commits a database password to git, notices a minute later, and pushes a second commit that
  removes it. They ask if they are fine now. What do you tell them?
ideas:
  - id: no-secret-is-best
    title: The safest secret
    idea: >-
      One that does not exist. A role, or a database login through IAM, gives short-lived access with nothing to
      store. Look for that before choosing where to keep a password.
  - id: fetch-when-needed
    title: Where a workload should get one
    idea: >-
      From a secrets store, while it runs, using its own role. Access is given for one secret, every read is
      recorded, and the code and the image hold nothing.
  - id: environment-leaks
    title: The trouble with environment variables
    idea: >-
      They are easy to read for anyone who can see the settings, and they end up in logs, crash reports and
      child processes. They also need a redeploy to change.
  - id: leaked-means-replace
    title: What to do with a leaked secret
    idea: >-
      Replace it. Deleting the commit leaves it in the history and in every copy. Make a new one, move everyone
      over, switch off the old one, then look at what was done with it.
  - id: rotation-without-outage
    title: Changing one without breaking things
    idea: >-
      Two valid credentials overlap for a while. Applications must fetch again when a login fails, or the
      rotation you automated becomes the outage.
  - id: one-reader-each
    title: How far one leak spreads
    idea: >-
      One secret per service and environment, readable by one role. A password shared by ten services leaks from
      the weakest and cannot be changed without all ten.
checks:
  - q: Why is deleting a committed secret in a new commit not enough?
    a: It is still in the repository history and in every clone. The secret has to be revoked and rotated.
  - q: What is the best kind of secret?
    a: One that does not exist. Roles and short-lived credentials remove the need for a stored secret.
boss:
  questions:
    - ideas: [leaked-means-replace]
      q: An AWS access key is found in a public repository. What do you do, in order?
      rubric:
        - Deactivate or delete the key immediately, since removing the commit does not help
        - Review CloudTrail for activity by that key, including resource creation and IAM changes
        - Remove anything the attacker created and check for persistence
        - Fix the cause with secret scanning and by replacing long-lived keys with roles
      followups:
        - How quickly do attackers typically find keys pushed to public repositories?
    - ideas: [fetch-when-needed, no-secret-is-best]
      q: Where should an application running on ECS or Lambda get its database credentials, and how?
      rubric:
        - From Secrets Manager or Parameter Store at runtime
        - Access granted to the workload's role for that specific secret only
        - The secret is encrypted with KMS and each retrieval is logged
        - Rotation is automated, or the password is removed with IAM database authentication
      followups:
        - What is the trade-off of caching the secret in the application?
    - ideas: [environment-leaks, fetch-when-needed]
      q: Compare storing secrets in environment variables with fetching them from a secrets store at runtime.
      rubric:
        - Environment variables are visible in task or function configuration and can leak through logs, crash dumps and child processes
        - A secrets store gives per-secret access control, audit and rotation
        - Runtime fetch adds a dependency and latency, mitigated with caching
      followups:
        - When is an environment variable an acceptable place for a secret?
    - ideas: [rotation-without-outage, one-reader-each]
      q: >-
        A database password shared by six services has not changed in four years, because last time it caused an outage. Get
        them to a place where it changes every month without anyone noticing.
      rubric:
        - Give each service its own database user and its own secret, so they can change one at a time
        - Keep the old credential valid while the new one is taken up, for example by alternating between two users
        - Services fetch the secret at runtime, cache it briefly, and fetch again when a login fails
        - Automate it, try it outside production first, and alert when a rotation fails
      followups:
        - One of the six cannot be changed to fetch at runtime. What do you do?
    - ideas: [no-secret-is-best, one-reader-each]
      q: >-
        A new service needs to read an S3 bucket, a PostgreSQL database on RDS, and an outside payment provider that gives
        out an API key. For each, how does it prove who it is, and what has to be stored?
      rubric:
        - S3 uses the service's role, and nothing is stored
        - RDS can use IAM database authentication with a short-lived token, or a rotated password in a secrets store
        - The payment key has to be stored in a secrets store, readable only by this service's role
        - For the payment key, limits what it can do at the provider where possible, and plans how to replace it
      followups:
        - Which of the three would worry you most in a breach, and why?
    - move: spot
      ideas: [environment-leaks, one-reader-each, fetch-when-needed]
      q: >-
        This Terraform sets up a billing service that reads one database password from Secrets Manager while it runs. Mark what
        exposes a secret or lets the service read more than its own.
      exhibit:
        title: billing.tf
        language: hcl
        text: |
          resource "aws_secretsmanager_secret" "db" {
            name       = "billing/db"
            kms_key_id = aws_kms_key.billing.arn
          }
          resource "aws_iam_role_policy" "billing" {
            role = aws_iam_role.billing.id
            policy = jsonencode({
              Version = "2012-10-17"
              Statement = [{
                Effect   = "Allow"
                Action   = "secretsmanager:GetSecretValue"
                Resource = "*"
              }]
            })
          }
          resource "aws_lambda_function" "billing" {
            function_name = "billing"
            role          = aws_iam_role.billing.arn
            image_uri     = var.image_uri
            package_type  = "Image"
            environment {
              variables = {
                DB_SECRET_ARN = aws_secretsmanager_secret.db.arn
                PAYMENTS_KEY  = "pk-demo-51c0ffee"
              }
            }
          }
          output "billing_function" {
            value = aws_lambda_function.billing.arn
          }
      problems:
        - find: 'Resource = "*"'
          why: >-
            The role can read every secret in the account. It should name the one secret this service uses.
        - find: 'PAYMENTS_KEY  = "pk-demo-51c0ffee"'
          why: >-
            The key is now in the code, its history, the Terraform state and the function's settings. It belongs in Secrets
            Manager, like the database password. Passing the ARN of a secret, as the line above does, is fine.
---
## What counts as a secret

Anything that grants access to whoever holds it: passwords, API keys, private keys, tokens, connection strings with a password inside, and webhook addresses that work without a login.

The trouble with all of them is the same. They work for a thief exactly as they work for you.

## First, try not to have one

| Need | Without a stored secret |
|---|---|
| Call an AWS service | The workload's role |
| Log in to RDS or Aurora | IAM database authentication, which gives a token valid for 15 minutes |
| Deploy from a pipeline | OIDC federation to a role |
| One service calling another | Roles and signed requests, or mutual TLS |

What is left is mostly outside services that only hand out keys. Those need a store.

## The store

On AWS there are two common choices.

| | Secrets Manager | Parameter Store, SecureString |
|---|---|---|
| Encrypted with KMS | Yes | Yes |
| Rotation built in | Yes | No |
| Cost | Per secret and per call | Free at the standard level |

Use Secrets Manager for anything that should rotate. Parameter Store is fine for settings and for keys that seldom change.

A store gives you four things a file cannot: access per secret, a record of every read, one place to change it, and encryption you control.

## How a workload should get it

1. The service runs with its own **role**.
2. The role may read **one named secret**.
3. The code asks for it **while running** and keeps it in memory for a few minutes.
4. If a login fails, it asks again, because the secret may just have changed.

Nothing sits in the repository, the image, or the deployment settings.

`secretsmanager:GetSecretValue` on `*` spoils this. One compromised service then hands over every secret you own.

## Environment variables

They are common and better than a password in code. Know how they leak:

- People who can view the function or task settings can often read the values.
- Error reporters and debug pages like to print the whole environment.
- Child processes inherit them.
- Changing one means deploying again, so nobody changes them.

Putting the secret's **name or ARN** in a variable is fine. It says where to look, and looking needs permission. Some platforms can also fill a variable from the store at start. That keeps the value out of the settings, and the other problems stay.

## Rotation

A secret that changes regularly is worth less to a thief. It also proves that you *can* change it, which you will be glad of on the day it leaks.

What makes it safe is **overlap**. There must be a time when old and new both work. The usual way is two database users: the application uses A while B gets a new password, then switches to B. Next time it goes the other way.

What makes it fail is an application that reads the secret once at start and keeps it forever. The rotation works, and an hour later nothing can log in.

## When one leaks

The order matters.

1. **Replace it.** Create a new one, move the application over, disable the old one. If it gives broad access or is already public, disable it first and accept the outage.
2. **Look.** What was done with it since it leaked? Check CloudTrail, the database logs or the provider's records.
3. **Clean up.** Remove anything the attacker made, such as new users, keys or servers.
4. **Then** tidy the history, and find out why nothing caught it.

Removing the commit is not step one. The secret is still in the history, in every clone, and in the hands of the bots that watch public repositories for new keys. Assume that a key pushed to a public repository was found within minutes.

## Finding them before others do

- A scanner such as **gitleaks** on the developer's machine, before the commit.
- The same in the pipeline, since local hooks can be skipped.
- Push protection on the code host, which refuses the push.
- A sweep of the whole history once, because old secrets still work.
- Do not forget images, logs, tickets, wikis and chat.

## In a review

1. Which secrets does this service hold, and which could be a role instead?
2. Who can read each one? Is there a `*` in the policy?
3. When was it last changed, and what broke?
4. If it leaked right now, how long until the old one stops working?
