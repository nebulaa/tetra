---
title: CloudTrail, Config and GuardDuty
level: intermediate
needs: [iam.policy-evaluation]
summary: |
  Three services answer three different questions. CloudTrail records API activity, so it tells
  you who did what, when and from where. Config records resource configuration over time and
  checks it against rules. GuardDuty analyses CloudTrail, VPC flow and DNS data for signs of
  compromise and raises findings. Security Hub gathers findings in one place. Management events
  are logged by default, while data events such as S3 object reads must be turned on.
sheets: [Logging_Cheat_Sheet.md]
resources:
  - {title: "What is AWS CloudTrail", url: "https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-user-guide.html", type: doc, source: AWS}
  - {title: "What is Amazon GuardDuty", url: "https://docs.aws.amazon.com/guardduty/latest/ug/what-is-guardduty.html", type: doc, source: AWS}
  - {title: "What is AWS Config", url: "https://docs.aws.amazon.com/config/latest/developerguide/WhatIsConfig.html", type: doc, source: AWS}
  - {title: "Stratus Red Team, attack emulation for the cloud", url: "https://github.com/DataDog/stratus-red-team", type: tool, source: Datadog}
opener: >-
  Something in your AWS account changed last Tuesday, and now a database is reachable from the internet. Which
  questions do you need answered, and where would you look for each?
ideas:
  - id: who-did-it
    title: Finding who did what
    idea: >-
      CloudTrail. It records calls to AWS: who, what, when, from where, and whether it was refused. Start any
      investigation there.
  - id: what-it-looked-like
    title: Finding how something was set
    idea: >-
      Config. It keeps the settings of each resource over time, so it can say the rule was open from two until
      four. It notices bad settings. It does not stop them.
  - id: is-it-hostile
    title: Finding what looks like an attack
    idea: >-
      GuardDuty. It reads calls, network flows and DNS by itself and points at behaviour that looks wrong. It
      knows nothing about your business, so the odd thing only you would notice is yours to detect.
  - id: reads-are-not-logged
    title: The gap in the record
    idea: >-
      Reading data is not recorded by default. Without data events nobody can say which files were taken, and
      you cannot turn them on for last week.
  - id: role-to-person
    title: From a role back to a person
    idea: >-
      An event shows a role and a session name. The earlier AssumeRole call shows who took the role. Session
      names that carry the person's name save you that step.
checks:
  - q: What is the difference between a CloudTrail management event and a data event?
    a: >-
      Management events are control plane operations such as creating a role or changing a bucket policy.
      Data events are operations on the data itself, such as S3 GetObject or Lambda Invoke, and are not logged by default.
  - q: Which service tells you a security group was open to the world for two hours last Tuesday?
    a: Config, through its configuration history. CloudTrail tells you who made each change.
boss:
  questions:
    - ideas: [who-did-it, role-to-person]
      q: What does a CloudTrail event record, and which fields do you look at first in an investigation?
      rubric:
        - It records an API call with the identity that made it, the time, the action and the parameters
        - userIdentity shows the principal and, for role sessions, the session and who assumed it
        - eventName and eventSource show what was done, with requestParameters for the details
        - sourceIPAddress, userAgent and errorCode help judge whether the activity is expected
      followups:
        - How do you trace a role session back to the human or workload that assumed the role?
    - ideas: [reads-are-not-logged]
      q: S3 data events are off by default. Why does that matter, and how do you decide where to enable them?
      rubric:
        - Without data events there is no record of which objects were read, so data theft cannot be scoped
        - Data events are high volume and cost money
        - Enable them selectively on buckets that hold sensitive data
        - Decide before an incident, because they cannot be recovered afterwards
      followups:
        - After a breach, the regulator asks which customer files were accessed. What do you need to have had in place?
    - ideas: [is-it-hostile]
      q: How does GuardDuty detect compromised instance credentials, and what are its limits?
      rubric:
        - It analyses CloudTrail, VPC Flow Logs and DNS logs without you configuring log sources
        - It flags behaviour such as instance role credentials used from outside AWS or from another account
        - It relies on known indicators and anomalies, so careful or novel activity can be missed
        - Findings need triage and a response path, or they are just noise
      followups:
        - What would you build on top of GuardDuty for threats specific to your application?
    - ideas: [what-it-looked-like, who-did-it]
      q: >-
        A security group was open to the internet for two hours last week, and somebody closed it again. Reconstruct the story.
        What does each service tell you, and what can none of them tell you?
      rubric:
        - Config shows the settings before, during and after, with times
        - CloudTrail shows which identity opened and closed it, and from where
        - VPC Flow Logs, if they were on, show who connected during those two hours
        - None of them shows what was said inside those connections, or why the change was made, so ask the person and check the server's own logs
      followups:
        - What would have told you on the day itself?
    - ideas: [is-it-hostile, reads-are-not-logged]
      q: >-
        GuardDuty has been on for a year and has raised 900 findings. Nobody has looked at them since spring. The team wants to
        buy another detection product. What do you say?
      rubric:
        - Detection without a response changes nothing, and a second tool would add to the pile
        - Route serious findings to people who must act, with an owner and a time limit
        - Suppress patterns you have checked and understood, narrowly and with a reason written down
        - Work through the old ones by severity first, since some of them may be real
      followups:
        - How would you prove after three months that this works?
    - move: spot
      ideas: [who-did-it, role-to-person]
      q: >-
        These are shortened CloudTrail events from one morning in the production account. The pipeline deploys from GitHub, and
        Ana is on call and works from 198.51.100.7. Mark the events that belong to an attacker.
      exhibit:
        title: CloudTrail, 111122223333, times in UTC
        language: text
        text: |
          08:02  role/deploy      s/github-4411   192.0.2.9      ecs:UpdateService
          08:15  role/oncall      s/ana           198.51.100.7   ec2:DescribeInstances
          08:31  role/bookings    s/i-0c5d1e2f    203.0.113.66   sts:GetCallerIdentity
          08:31  role/bookings    s/i-0c5d1e2f    203.0.113.66   s3:ListBuckets  AccessDenied
          08:33  role/oncall      s/ana           198.51.100.7   logs:StartQuery
          08:36  role/bookings    s/i-0c5d1e2f    203.0.113.66   iam:CreateUser  AccessDenied
          08:40  role/deploy      s/github-4412   192.0.2.9      ecs:UpdateService
          08:44  role/bookings    s/i-0c5d1e2f    10.0.4.17      dynamodb:Query
          08:52  role/oncall      s/ana           198.51.100.7   ec2:DescribeSecurityGroups
          08:58  role/reporting   s/nightly       10.0.4.80      s3:GetObject
      problems:
        - find: '08:31  role/bookings    s/i-0c5d1e2f    203.0.113.66   sts:GetCallerIdentity'
          why: >-
            The session belongs to an instance, and the call comes from the internet. Asking who am I is a typical first move
            with stolen credentials.
        - find: '08:31  role/bookings    s/i-0c5d1e2f    203.0.113.66   s3:ListBuckets  AccessDenied'
          why: >-
            The same outside address looks for something to steal, and the booking application never lists buckets.
        - find: '08:36  role/bookings    s/i-0c5d1e2f    203.0.113.66   iam:CreateUser  AccessDenied'
          why: >-
            Trying to create a user is an attempt to stay. At 08:44 the real instance uses the same role from inside the
            network, which is normal.
---
## Three questions

| Service | Answers | Example |
|---|---|---|
| CloudTrail | Who did what, when, from where? | `ana` opened port 5432 at 14:02 from this address |
| Config | How was it set, and since when? | The port was open from 14:02 to 16:10 |
| GuardDuty | Does this look like an attack? | A server's credentials are being used from another country |

None replaces the others. An investigation usually walks between all three.

## CloudTrail

Every action in AWS is an API call, and CloudTrail records calls.

| Kind of event | Example | Recorded by default? |
|---|---|---|
| Management | Create a role, change a bucket policy | Yes |
| Data | Read an object, invoke a function | No, and it costs extra |
| Network activity | Calls through a VPC endpoint | No |
| Insights | An unusual rate of calls or errors | No |

Without any setup you get **event history**: 90 days of management events, one Region at a time. For more, create a **trail**, which writes to S3 and keeps events as long as you want.

Events do not arrive instantly. Expect to wait some minutes, which matters when you watch an attacker live.

### Reading an event

Look at these first:

- `eventName` and `eventSource`: what was done, to which service.
- `userIdentity`: who. For a role this includes the **session name**.
- `sourceIPAddress` and `userAgent`: from where, and with what.
- `errorCode`: refused calls are often the clearest sign. Someone testing what a stolen key can do leaves a trail of `AccessDenied`.
- `requestParameters`: the details, such as which user or which policy.

### From role to person

Most calls are made by roles, and a role is not a person. Find the `AssumeRole` event that created the session. It says who took the role. With single sign-on, the session name is usually the person's user name. For EC2 it is the instance ID. For pipelines, set it to the run number, so that one look at an event leads to the exact run.

### The gap

Reading data is a data event, off by default. If files are stolen from a bucket without data events, you will know that the thief *could* read it and not what they *did* read. You will then have to assume everything.

Turn data events on for the stores whose loss you would have to report. You cannot do it afterwards.

## Config

Config records the settings of your resources each time they change, so you can see the past.

It also checks settings against **rules**, such as "no security group opens port 22 to everyone", and can start a repair. By then the change has already happened. Think of Config as a camera and not as a lock. Stopping a change beforehand is the job of policies, covered under Guardrails.

## GuardDuty

GuardDuty reads CloudTrail management events, VPC flow data and DNS lookups, and compares them with known bad addresses and with normal behaviour. It takes its own copy, so you do not need to turn on flow logs for it.

More can be added: S3 data events, Lambda, EKS audit logs, and an agent that watches running programs. It can also connect several weak signals into one **attack sequence**, rated critical.

Know what it does not see:

- **DNS through another resolver.** It only sees lookups through the one AWS provides.
- **Your business.** A support agent who opens 4,000 customer records in an hour is using a normal permission in a normal way. Only you know that it is odd.
- **Anything careful enough** to look like your usual traffic.

So write a few detections of your own for the things that would hurt you most.

## Security Hub

Findings come from many tools. **Security Hub** gathers them in one place and connects related ones. Its older part, now called **Security Hub CSPM**, checks your accounts against standards such as the CIS benchmarks.

## Making findings count

A finding nobody reads is a log line that cost money.

1. Send high and critical findings to whoever is on call, through EventBridge.
2. Give each kind an owner and a written first step.
3. Suppress a pattern once you understand it. Keep the rule narrow, and write down why.
4. Try it. Tools such as Stratus Red Team imitate attacks safely in a test account. Did anyone notice?

## In a review

1. Is there a trail for every Region and every account?
2. Which buckets have data events, and which should?
3. Who received the last critical finding, and what did they do?
4. Can you get from a role session to a person in five minutes?
