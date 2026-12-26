---
title: Logging architecture
level: advanced
needs: [detection.cloudtrail-config-guardduty]
summary: |
  Logs are only evidence if the attacker cannot change them. A sound design uses an organization
  trail that member accounts cannot alter, delivers logs to a dedicated log archive account with
  immutable storage, and gives a separate security tooling account delegated administration of
  the detection services. Guardrails stop logging being disabled. Then the question becomes
  which logs to collect, how long to keep them and how to search them during an incident.
sheets: [Logging_Cheat_Sheet.md, Logging_Vocabulary_Cheat_Sheet.md]
resources:
  - {title: "Creating a trail for an organization", url: "https://docs.aws.amazon.com/awscloudtrail/latest/userguide/creating-trail-organization.html", type: doc, source: AWS}
  - {title: "AWS Security Reference Architecture", url: "https://docs.aws.amazon.com/prescriptive-guidance/latest/security-reference-architecture/", type: doc, source: AWS}
  - {title: "Logging Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html", type: doc, source: OWASP}
opener: >-
  An attacker becomes administrator of one of your accounts. Your logs for that account are stored in a bucket
  in the same account. What would you do next if you were the attacker, and how could the defender have spoiled
  it?
ideas:
  - id: out-of-reach
    title: Where logs must live
    idea: >-
      In another account that the people and attackers in this one cannot touch. An administrator can delete
      anything in their own account, evidence included.
  - id: one-trail-for-all
    title: One trail for everybody
    idea: >-
      An organization trail covers every account, new ones too, and the accounts it watches cannot stop or
      change it.
  - id: hard-to-delete
    title: Making the archive stubborn
    idea: >-
      Object Lock keeps logs from being deleted before their time, even by someone with rights over the archive.
      Validation files show whether anything was changed.
  - id: collect-for-questions
    title: Choosing what to collect
    idea: >-
      Start from the questions you will be asked after an incident and collect what answers them. Collecting
      everything costs a fortune and still leaves gaps.
  - id: stored-is-not-watched
    title: When a log is worth having
    idea: >-
      When it can be searched quickly, holds who and where, and something watches it. Test a detection by
      causing the event and seeing whether an alert arrives.
  - id: logs-hold-secrets
    title: What should never be in a log
    idea: >-
      Passwords, tokens, and more personal data than you need. Many people read logs and they are kept for
      years, so a secret in a log has leaked.
checks:
  - q: Why send logs to a separate account?
    a: So that an attacker or administrator in the workload account cannot read, alter or delete the evidence of what they did.
  - q: What is a delegated administrator account for security services?
    a: A member account given authority to manage a service such as GuardDuty or Security Hub across the organization, so the management account is not used for daily operations.
boss:
  questions:
    - ideas: [one-trail-for-all, out-of-reach, hard-to-delete]
      q: Design a logging architecture for a multi-account AWS organization.
      rubric:
        - An organization-wide CloudTrail trail covering all regions and accounts
        - Delivery to a bucket in a dedicated log archive account with restricted access
        - Integrity protections such as log file validation, versioning and Object Lock
        - A separate security tooling account with delegated administration for GuardDuty, Security Hub and Config aggregation
        - SCPs preventing member accounts from disabling or altering logging
      followups:
        - Who should have access to the log archive account, and how do investigators read the logs?
    - ideas: [collect-for-questions]
      q: Beyond CloudTrail, which log sources would you collect, and how do you decide?
      rubric:
        - Network sources such as VPC Flow Logs and DNS query logs
        - Service logs such as load balancer, WAF, S3 access or data events, and EKS audit logs
        - Application and operating system logs
        - Decide by the questions you must answer in an incident and by cost, starting with sensitive workloads
      followups:
        - How long would you retain them, and what drives that number?
    - ideas: [stored-is-not-watched, logs-hold-secrets]
      q: What makes a log useful for detection as opposed to just stored?
      rubric:
        - It is centralised and searchable within the time an incident allows
        - It is normalised or at least consistently structured so queries work across accounts
        - Detections and alerts are written against it and tested
        - It contains identity and context, and does not contain secrets or unnecessary personal data
      followups:
        - How do you test that a detection actually fires?
    - ideas: [hard-to-delete, out-of-reach]
      q: >-
        Your logs go to a separate archive account. An attacker gets hold of an administrator in that account too. What can
        they still do, and which settings limit it?
      rubric:
        - Without a lock they can delete the files, or add a lifecycle rule that expires them
        - Object Lock in compliance mode stops anybody deleting them before the date, administrators included
        - Validation files show later whether files were changed or removed
        - Very few people should have access, for reading only, with strong login and an alert on every use
      followups:
        - Why should the archive's administrators not be the administrators of the other accounts?
    - ideas: [logs-hold-secrets, collect-for-questions]
      q: >-
        To make debugging easier, a team logs every request in full, headers and body included, and sends it to the central
        platform with ten years of retention. What do you tell them?
      rubric:
        - The headers contain session cookies and tokens, so anyone who can read logs can act as the users
        - The bodies hold personal data that should not be copied, or kept longer than needed
        - Log who, what, which record, the result and a request ID, and remove or mask the rest before it leaves the application
        - Choose the retention by purpose, and treat tokens that were already logged as leaked
      followups:
        - A developer says that they cannot debug without the body. What could you offer?
    - move: repair
      ideas: [out-of-reach, hard-to-delete, one-trail-for-all]
      q: >-
        This is the policy of the log archive bucket. CloudTrail must be able to write, and only for the organization's own
        trail. The role investigator must be able to read. Nobody may delete, not even administrators of this account. Fix it.
      policy: resource
      exhibit:
        title: Bucket policy for acme-audit-logs
        language: json
        text: |
          {
            "Version": "2012-10-17",
            "Statement": [
              {
                "Sid": "TrailWrites",
                "Effect": "Allow",
                "Principal": { "Service": "cloudtrail.amazonaws.com" },
                "Action": "s3:PutObject",
                "Resource": "arn:aws:s3:::acme-audit-logs/*"
              },
              {
                "Sid": "Investigators",
                "Effect": "Allow",
                "Principal": { "AWS": "arn:aws:iam::333344445555:root" },
                "Action": "s3:*",
                "Resource": "arn:aws:s3:::acme-audit-logs/*"
              }
            ]
          }
      requests:
        - what: The organization's trail delivers a log file
          must: allow
          principal: cloudtrail.amazonaws.com
          action: s3:PutObject
          resource: arn:aws:s3:::acme-audit-logs/AWSLogs/111122223333/a.json.gz
          context: {"aws:SourceArn": "arn:aws:cloudtrail:eu-west-1:666677778888:trail/organization"}
        - what: The investigator reads a log file
          must: allow
          principal: arn:aws:iam::333344445555:role/investigator
          action: s3:GetObject
          resource: arn:aws:s3:::acme-audit-logs/AWSLogs/111122223333/a.json.gz
        - what: A stranger points their own trail at your bucket
          must: deny
          principal: cloudtrail.amazonaws.com
          action: s3:PutObject
          resource: arn:aws:s3:::acme-audit-logs/AWSLogs/777788889999/a.json.gz
          context: {"aws:SourceArn": "arn:aws:cloudtrail:eu-west-1:777788889999:trail/mine"}
        - what: An administrator of this account deletes a log file
          must: deny
          principal: arn:aws:iam::333344445555:role/administrator
          action: s3:DeleteObject
          resource: arn:aws:s3:::acme-audit-logs/AWSLogs/111122223333/a.json.gz
        - what: The investigator deletes a log file
          must: deny
          principal: arn:aws:iam::333344445555:role/investigator
          action: s3:DeleteObject
          resource: arn:aws:s3:::acme-audit-logs/AWSLogs/111122223333/a.json.gz
      solution: |
        {
          "Version": "2012-10-17",
          "Statement": [
            {
              "Sid": "TrailWrites",
              "Effect": "Allow",
              "Principal": { "Service": "cloudtrail.amazonaws.com" },
              "Action": "s3:PutObject",
              "Resource": "arn:aws:s3:::acme-audit-logs/*",
              "Condition": {
                "ArnEquals": { "aws:SourceArn": "arn:aws:cloudtrail:eu-west-1:666677778888:trail/organization" }
              }
            },
            {
              "Sid": "Investigators",
              "Effect": "Allow",
              "Principal": { "AWS": "arn:aws:iam::333344445555:role/investigator" },
              "Action": "s3:GetObject",
              "Resource": "arn:aws:s3:::acme-audit-logs/*"
            },
            {
              "Sid": "NobodyDeletes",
              "Effect": "Deny",
              "Principal": "*",
              "Action": ["s3:DeleteObject", "s3:DeleteObjectVersion"],
              "Resource": "arn:aws:s3:::acme-audit-logs/*"
            }
          ]
        }
---
## Think like the person deleting them

An attacker with administrator rights in an account will try to turn off the trail, delete the log files, switch off GuardDuty, and shorten retention. If all of that lives in the account they control, they will succeed.

So the first rule of logging is **distance**. Evidence belongs where the people it describes cannot reach it.

## The shape

```
workload accounts ──▶ log archive account      stores, almost nobody enters
                  ──▶ security tooling account  searches, detects, alerts
management account ──▶ owns the organization trail, used for little else
```

**Log archive account.** Holds the files. A handful of people can read, and nobody deletes.

**Security tooling account.** The security team works here. AWS lets you make it the **delegated administrator** for GuardDuty, Security Hub, Config and others, so it sees every account and nobody needs the management account for daily work.

Keeping the two apart matters. The tooling account is busy, with integrations and many users. The archive should be boring.

## One trail

An **organization trail** covers all accounts and, if you choose so, all Regions. New accounts are included from the start. Member accounts can see it, and cannot stop or change it.

Attackers like Regions nobody uses, so cover all of them.

## Making it stubborn

| Control | Stops |
|---|---|
| Separate account | An administrator of a workload account |
| Bucket policy that denies deletion | Mistakes, and people without the right to change the policy |
| **Object Lock** in compliance mode | Everyone, administrators and root included, until the date passes |
| **Log file validation** | Silent changes. CloudTrail writes signed digests every hour, and you can check files against them |
| SCP that denies stopping trails and detectors | An attacker blinding you from inside |

Validation tells you that something was changed. Object Lock keeps it from being changed. You want both.

Also limit who can write. The bucket policy should accept CloudTrail only on behalf of **your** trail, using `aws:SourceArn`. Otherwise a stranger can point their trail at your bucket and mix their logs with yours.

## What to collect

It is tempting to say "everything". That is expensive, and you will still miss something. Start from the questions you will be asked:

| Question after an incident | Source |
|---|---|
| Who changed this? | CloudTrail management events |
| Which files were read? | S3 data events |
| Did it talk to somewhere odd? | VPC Flow Logs, DNS query logs |
| What came through the front door? | Load balancer and firewall logs |
| What did this user do in our product? | Your application's own audit log |
| Who ran what in the cluster? | EKS audit logs |

The fifth row is the one teams forget, and customers ask about it first. AWS does not know what a "clinic" or an "invoice" is. Your application must record who looked at which record.

## How long

Break-ins are often discovered months later. A common choice is 90 days that can be searched quickly, and a year or more in cheap storage. Law and contracts may ask for more, and privacy rules may ask for less. Write down the reason for each number.

## What a good log line holds

- when, in UTC, with a time zone
- who, as an identity that leads to a person or a service
- from where
- what was done, to which record
- whether it worked
- an ID that links it to other lines about the same request

And what it must not hold: passwords, session cookies, tokens, card numbers, and whole request bodies. Logs are read by many people, copied to many tools and kept for years. A token in a log has leaked, so replace it.

## From stored to useful

A log helps only if someone can use it in time.

1. **Searchable.** Can you get an answer in minutes? Practise the query before you need it.
2. **Same shape.** Fields named the same way across sources let one query cover all of them. Security Lake converts many AWS sources into a common format.
3. **Watched.** Write detections for what matters: a trail stopped, a new administrator, a login as root, many refused calls.
4. **Tested.** Cause the event on purpose and wait. If nobody calls, the detection does not work, whatever the dashboard says.

Also alert on **silence**. A source that stops sending is either broken or being tampered with.

## In a review

1. Could an administrator of any workload account delete its logs?
2. Who can enter the archive account, and when did someone last do so?
3. Which question from the table above can you not answer today?
4. When was a detection last proven to fire?
