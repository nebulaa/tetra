---
title: Short-lived OIDC credentials
level: intermediate
needs: [secrets-and-identity.secrets-in-pipelines]
summary: |
  A pipeline can get cloud access without a stored key. The build platform signs a short statement about the job, the cloud checks it and hands out a credential for a short time. Nothing is left
  to steal from the settings. Everything now depends on the rule that says which jobs are accepted, and a rule that is too wide lets strangers in.
sheets: [Workload_Identity_Federation_Cheat_Sheet.md, GitHub_Actions_Security_Cheat_Sheet.md]
resources:
  - {title: "OpenID Connect reference, with all claims", url: "https://docs.github.com/en/actions/reference/security/oidc", type: doc, source: GitHub}
  - {title: "Configuring OpenID Connect in Amazon Web Services", url: "https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws", type: doc, source: GitHub}
  - {title: "Create a role for OpenID Connect federation", url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_create_for-idp_oidc.html", type: doc, source: AWS}
opener: >-
  A visitor to an office can get a master key to keep, or can show an identity card at the desk each time and get a badge that works until the evening. What has to be true for the second way to be
  safer than the first?
ideas:
  - id: proof-instead-of-key
    title: How it works without a stored key
    idea: >-
      The build platform signs a token that says which repository, branch and environment this job belongs to. The cloud checks the signature and the content, and returns a credential for a short time.
  - id: rule-is-everything
    title: What replaces the secret
    idea: >-
      A rule in the cloud that says which jobs are accepted. Millions of repositories get tokens from the same platform, so the rule must name yours.
  - id: subject-and-audience
    title: The two things to check
    idea: >-
      The audience says for whom the token was made. The subject says who asks, with repository and branch or environment. Without the subject, any repository gets in.
  - id: narrow-role
    title: What the role may do
    idea: >-
      A strict rule on who may enter does not help if the role is an administrator. Use one role for each purpose, with the few rights this deployment needs.
  - id: environment-hides-branch
    title: The trap with environments
    idea: >-
      If a job uses an environment, GitHub's default subject names the environment and not the branch. So the environment itself must say which branches may use it.
  - id: still-a-credential
    title: What remains dangerous
    idea: >-
      Harmful code in an accepted job gets the same credential. And it lives on until it runs out, even if the job has ended.
checks:
  - q: What does the "id-token" permission in a GitHub workflow allow?
    a: The job may ask GitHub for a signed token about itself. It gives no rights in the cloud. Those come from the role.
  - q: Does a cloud credential end when the job ends?
    a: No. It has its own lifetime. It works until it runs out or is cut off.
boss:
  questions:
    - ideas: [proof-instead-of-key, rule-is-everything]
      q: >-
        Explain to an engineer who has always used stored keys how a job can get into the cloud without one, and where the security lies now.
      rubric:
        - The platform signs a statement about the job, and the cloud checks signature and content
        - The cloud gives a credential that ends after a short time
        - There is nothing in the settings that could be stolen or forgotten
        - The security now lies in the rule on which jobs are accepted, and in the role's rights
      followups:
        - What does an attacker need now that they did not need before?
    - ideas: [subject-and-audience, rule-is-everything]
      q: >-
        A role's rule checks that the token comes from GitHub and is meant for AWS. Nothing else. Who can use this role, and how would they do it?
      rubric:
        - Everybody with a repository on GitHub, since all tokens come from the same issuer
        - They need the role's name, which is often found in public workflows or logs and is not a secret
        - They run a workflow in their own repository that asks for the role
        - The fix is to check the subject for the exact repository and branch or environment
      followups:
        - How would you find such roles in a hundred accounts?
    - ideas: [environment-hides-branch, subject-and-audience]
      q: >-
        The rule accepts the subject "repo:example/shop:environment:production". An engineer starts the deployment job from an unreviewed branch, and it works. Why, and what do you change?
      rubric:
        - With an environment, the subject does not contain the branch
        - Any branch may use the environment, unless the environment is limited
        - Limits the environment to the main branch, with approval
        - Mentions that somebody with enough rights can change the environment's settings, so these need protection as well
      followups:
        - Would a rule that names the branch instead be better?
    - ideas: [narrow-role, still-a-credential]
      q: >-
        "We use short-lived credentials now, so a compromised build is no longer a problem." What is right about this, and what is wrong?
      rubric:
        - Right, there is no lasting key, and an old log or an old laptop is worth nothing
        - Wrong, code in the accepted job can ask for the credential and act at once
        - What it can do depends on the role's rights, and minutes are enough for a lot
        - Keeps outside code out of the job with that right, and watches what the role does
      followups:
        - The credential has been stolen and has fifty minutes left. What can you do?
    - move: repair
      ideas: [subject-and-audience, rule-is-everything, environment-hides-branch]
      q: >-
        This role deploys the bookings service from GitHub. Only the job in the environment production of acme/bookings should be able to use it. Fix the trust policy.
      policy: trust
      exhibit:
        title: Trust policy on the role deploy-bookings
        language: json
        text: |
          {
            "Version": "2012-10-17",
            "Statement": [
              {
                "Effect": "Allow",
                "Principal": {
                  "Federated": "arn:aws:iam::111122223333:oidc-provider/token.actions.githubusercontent.com"
                },
                "Action": "sts:AssumeRoleWithWebIdentity",
                "Condition": {
                  "StringEquals": {
                    "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
                  },
                  "StringLike": {
                    "token.actions.githubusercontent.com:sub": "repo:acme*"
                  }
                }
              }
            ]
          }
      requests:
        - what: The deployment job in the environment production of acme/bookings
          must: allow
          principal: arn:aws:iam::111122223333:oidc-provider/token.actions.githubusercontent.com
          action: sts:AssumeRoleWithWebIdentity
          context: {"token.actions.githubusercontent.com:aud": sts.amazonaws.com, "token.actions.githubusercontent.com:sub": "repo:acme/bookings:environment:production"}
        - what: A pull request in acme/bookings
          must: deny
          principal: arn:aws:iam::111122223333:oidc-provider/token.actions.githubusercontent.com
          action: sts:AssumeRoleWithWebIdentity
          context: {"token.actions.githubusercontent.com:aud": sts.amazonaws.com, "token.actions.githubusercontent.com:sub": "repo:acme/bookings:pull_request"}
        - what: A different repository of the company, acme/assistant
          must: deny
          principal: arn:aws:iam::111122223333:oidc-provider/token.actions.githubusercontent.com
          action: sts:AssumeRoleWithWebIdentity
          context: {"token.actions.githubusercontent.com:aud": sts.amazonaws.com, "token.actions.githubusercontent.com:sub": "repo:acme/assistant:environment:production"}
        - what: A stranger who has registered an organization whose name begins with the same letters
          must: deny
          principal: arn:aws:iam::111122223333:oidc-provider/token.actions.githubusercontent.com
          action: sts:AssumeRoleWithWebIdentity
          context: {"token.actions.githubusercontent.com:aud": sts.amazonaws.com, "token.actions.githubusercontent.com:sub": "repo:acme-fans/bookings:environment:production"}
        - what: A token from the right job that was made for a different service
          must: deny
          principal: arn:aws:iam::111122223333:oidc-provider/token.actions.githubusercontent.com
          action: sts:AssumeRoleWithWebIdentity
          context: {"token.actions.githubusercontent.com:aud": registry.example, "token.actions.githubusercontent.com:sub": "repo:acme/bookings:environment:production"}
      solution: |
        {
          "Version": "2012-10-17",
          "Statement": [
            {
              "Effect": "Allow",
              "Principal": {
                "Federated": "arn:aws:iam::111122223333:oidc-provider/token.actions.githubusercontent.com"
              },
              "Action": "sts:AssumeRoleWithWebIdentity",
              "Condition": {
                "StringEquals": {
                  "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
                  "token.actions.githubusercontent.com:sub": "repo:acme/bookings:environment:production"
                }
              }
            }
          ]
        }
    - ideas: [rule-is-everything, narrow-role, still-a-credential]
      q: >-
        You review a proposal to let forty repositories deploy with one shared role, "since the credentials are short-lived anyway". What do you answer, and what do you suggest that does not make
        forty times the work?
      rubric:
        - Each of the forty could then do what all of them can, and one weak repository opens everything
        - In the logs, it would be hard to see which one acted
        - Suggests one role for each repository and environment, made from a template
        - The rule contains the repository's exact name, filled in by the template, and the role's rights are limited to its own service
      followups:
        - A forty-first repository is created tomorrow. What has to happen?
---

## The idea

A stored key has two weaknesses. It works for whoever has it, and it works until somebody ends it. So let us not store one.

```
job ──"who am I?"──▶ build platform
    ◀── signed token: "repo example/shop, environment production" ──
job ── token ──▶ cloud ── checks signature, audience, subject ──▶ role
    ◀── credential, valid for a short time ──
```

This is called **workload identity federation**. The token follows a standard named **OpenID Connect** (OIDC), the same one that is behind "Sign in with ...". Here, it is a job that signs in.

In a GitHub workflow, the job needs one permission:

```yaml
permissions:
  id-token: write     # may ask for a token about itself
  contents: read
```

The name sounds like a lot. It only means "may request a proof of identity". What the job may do in the cloud is decided there.

## The rule

The cloud now needs to know **which** jobs to accept. In AWS, that is the role's trust policy:

```json
"Condition": {
  "StringEquals": {
    "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
    "token.actions.githubusercontent.com:sub": "repo:example/shop:environment:production"
  }
}
```

- **`aud`**, the audience: this token was made for AWS, and not for some other service.
- **`sub`**, the subject: this exact repository and environment.

GitHub signs tokens for **everybody's** repositories with the same keys. So "it comes from GitHub" means nothing. If the subject is missing, any stranger can use your role from a repository of their own. The role's name is not a secret.

### Rules that are too wide

| Rule | Who gets in as well |
|---|---|
| no `sub` | Every repository on GitHub |
| `repo:example*` | An organization called `example-fans` |
| `repo:example/*` | Every repository of the company, the forgotten ones too |
| `repo:example/shop:*` | Every branch and every pull request from inside the repository |

Write the whole subject without a star, if you can.

## What the subject looks like

| Job | Subject |
|---|---|
| on a branch | `repo:example/shop:ref:refs/heads/main` |
| with an environment | `repo:example/shop:environment:production` |
| for a pull request | `repo:example/shop:pull_request` |

**Newer repositories look different.** For repositories made, renamed or moved after 15 July 2026, GitHub adds fixed numbers for owner and repository, in the form `repo:example@1234/shop@5678:...`. The reason is a good one. A name can be given up and registered by somebody else. The number cannot. Look at what your job really sends before you write the rule.

**Mind the environment.** If the job uses one, then the branch is no longer in the subject. The rule above says "production" and not "main". So limit the environment itself to the main branch, and ask for an approval.

## What it may do

The rule decides **who** enters. The role's permissions decide **what** they may do. Both have to be narrow. A strict rule on an administrator role is a very good door in front of everything you own.

Use one role for each repository and environment. Create them from a template, so that forty roles are not forty times the work.

## What is still there

- **Code in the accepted job** can ask for the credential like you do. So nothing from outside should run there.
- **The credential outlives the job.** In AWS, it lasts an hour unless you say otherwise. Fifteen minutes is the least. Ask for what the job needs.
- **The old key.** Many companies set all this up and leave the stored key where it was, just in case. Then nothing has been gained. Delete it.

## In a review

1. Does the rule check the audience **and** the full subject?
2. Is there a star in it, and who could fit?
3. If it names an environment, which branches may use that environment?
4. What can the role do, at most?
5. Is the old key really gone?
