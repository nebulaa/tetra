---
title: AWS incident response
level: advanced
needs: [detection.logging-architecture]
summary: |
  Responding in the cloud follows the usual phases of preparation, detection, containment,
  eradication, recovery and lessons learned, but the tools are API calls. Containment means
  revoking sessions, deactivating keys, and isolating resources with security groups, without
  destroying evidence. Evidence is CloudTrail, snapshots and logs. Preparation decides the
  outcome, meaning responder access that already exists, logs that are already on, and
  runbooks that have been rehearsed.
resources:
  - {title: "AWS Security Incident Response Guide", url: "https://docs.aws.amazon.com/security-ir/latest/userguide/", type: paper, source: AWS}
  - {title: "Incident Response Recommendations, SP 800-61 Rev. 3", url: "https://csrc.nist.gov/pubs/sp/800/61/r3/final", type: paper, source: NIST}
  - {title: "AWS customer playbook framework", url: "https://github.com/aws-samples/aws-customer-playbook-framework", type: tool, source: AWS Samples}
  - {title: "flaws2.cloud, defender path", url: "http://flaws2.cloud/", type: lab, source: Scott Piper}
opener: >-
  It is three in the morning, and an alert says that one of your servers is being controlled by someone else. A
  colleague wants to delete it at once. What do you say?
ideas:
  - id: contain-first
    title: What to do first
    idea: >-
      Stop the harm without destroying the evidence. Cut the network, switch off the key, end the sessions.
      Deleting comes later, once you know what happened.
  - id: keep-evidence
    title: What vanishes if you are quick
    idea: >-
      Memory, running programs and temporary files go when the machine stops. Take a snapshot and save the logs
      before anything is shut down or replaced.
  - id: sessions-outlive-keys
    title: Why switching off a key is not enough
    idea: >-
      Sessions that were already issued keep working until they expire. End them with a policy that refuses
      anything issued before now.
  - id: look-for-the-second-door
    title: How attackers come back
    idea: >-
      New users, keys, roles, trust policies, scheduled functions, changed images. Search everything the
      identity did, in every Region, and remove it all together.
  - id: decided-beforehand
    title: What decides how it goes
    idea: >-
      Preparation. Access for responders, logs, runbooks, phone numbers, and who may take the shop offline are
      settled on a quiet day, and practised.
checks:
  - q: How do you contain a compromised IAM role without deleting it?
    a: Revoke its active sessions with a deny policy conditioned on token issue time, then fix how the credentials were obtained.
  - q: Why snapshot a compromised instance's volume before terminating it?
    a: The disk holds evidence of what the attacker did. Terminating first destroys it.
boss:
  questions:
    - ideas: [contain-first, look-for-the-second-door, sessions-outlive-keys]
      q: An IAM user's access key is confirmed compromised and in active use. Give your containment steps and their order.
      rubric:
        - Deactivate the key first, which stops use while preserving it for investigation
        - Review CloudTrail for everything the key did, across all regions
        - Look for persistence such as new users, keys, roles, policies, or modified trust policies
        - Remove attacker-created resources and rotate any other credentials the key could have read
      followups:
        - The attacker created a new role with a trust policy to an external account. Why does deactivating the key not end the incident?
    - ideas: [keep-evidence, contain-first]
      q: How do you isolate a compromised EC2 instance while preserving evidence?
      rubric:
        - Swap its security group for one with no inbound or outbound access, or otherwise cut network paths
        - Snapshot the volumes and capture memory if possible before any shutdown
        - Remove it from load balancers and autoscaling so it is not replaced or terminated
        - Tag it and restrict access, and revoke the instance role's sessions
      followups:
        - Why does changing the security group not cut already-established connections in every case?
    - ideas: [decided-beforehand]
      q: What has to be in place before an incident for the response to go well?
      rubric:
        - Logging already enabled and retained, including the data events needed to scope impact
        - Pre-provisioned responder access, such as an incident response role in every account
        - Runbooks for the most likely scenarios and people who have practised them
        - Contacts, decision authority and communication paths agreed in advance
      followups:
        - How would you run a realistic exercise without touching production?
    - ideas: [look-for-the-second-door, sessions-outlive-keys]
      q: >-
        On Friday the team removed an attacker's access key and closed the case. On Monday the attacker is back. Name the ways
        that could happen, and how you would search for each.
      rubric:
        - They created another way in, such as a user, a key, a role or a changed trust policy, which shows in CloudTrail as IAM changes
        - They took a role session that outlived the key, so check for AssumeRole calls made with it
        - They left something running, such as a function, a scheduled task or a server in a Region nobody uses
        - The original hole was never closed, so they simply came in the same way again
      followups:
        - How would you decide that this time you have found everything?
    - ideas: [contain-first, decided-beforehand]
      q: >-
        The only way to stop an attacker who is copying patient records right now is to take the booking system offline. It is
        Monday, nine in the morning. How is that decision made, and by whom?
      rubric:
        - Weigh the harm of the ongoing theft against the harm of the outage, which also affects patients
        - Look quickly for a smaller cut, such as ending one role's sessions or blocking one path out
        - The person with authority should have been named beforehand, with a deputy, so nobody has to hunt for them
        - Write down the time, the facts known and the reason, because it will be asked about later
      followups:
        - Who has to be told in the first day, and who tells them?
    - move: spot
      ideas: [keep-evidence, contain-first, sessions-outlive-keys]
      q: >-
        This runbook is for a server that may be compromised. It was written in a hurry. Mark the steps that destroy evidence
        or leave the attacker with access.
      exhibit:
        title: Runbook, compromised server
        language: text
        text: |
          1. Write down the time, who you are and what the alert says.
          2. Take the server out of the load balancer and the scaling group.
          3. Reboot it, to stop anything the attacker is running.
          4. Attach the isolation security group, which allows nothing in or out.
          5. Take a snapshot of every disk and copy it to the forensics account.
          6. Leave the server's role as it is, since the server is now isolated.
          7. Search CloudTrail for everything the role did in the last 30 days.
          8. Tell the incident lead what you found.
          9. Restart the service from the same image as before.
          10. Keep the server and the snapshots until the lead closes the case.
      problems:
        - find: '3. Reboot it, to stop anything the attacker is running.'
          why: >-
            A reboot clears memory, running programs and open connections, which is evidence you cannot get back. Isolate it
            and capture memory while it is still running.
        - find: "6. Leave the server's role as it is, since the server is now isolated."
          why: >-
            Credentials that were already stolen work from anywhere. End the role's sessions, or the attacker carries on
            without the server.
        - find: '9. Restart the service from the same image as before.'
          why: >-
            The same image has the same hole. Find out how they got in and fix that before you bring it back.
---
## The phases

| Phase | Question |
|---|---|
| Prepare | Could we respond tonight? |
| Detect | Is it real, and how bad? |
| Contain | How do we stop the harm? |
| Remove | Is every trace of them gone? |
| Recover | Is it safe to come back? |
| Learn | What do we change? |

They overlap. You will find something new while removing, and go back to containing. What the cloud changes is the tools. Containing is a set of API calls, evidence is a set of logs and snapshots, and the attacker may never have touched a server.

## Contain without destroying

The first instinct is to delete the thing. Deleting stops that thing, loses the evidence, and tells the attacker you have seen them, while their other ways in stay open.

**A leaked access key**

1. **Deactivate** it. Do not delete it. It stops working, and it still exists for your investigation.
2. End sessions that were made with it.
3. Look at everything it did, in every Region.

**A role**

Sessions cannot be deleted one at a time. Attach a policy that refuses every session issued before now:

```json
{
  "Effect": "Deny",
  "Action": "*",
  "Resource": "*",
  "Condition": {
    "DateLessThan": { "aws:TokenIssueTime": "2026-12-01T03:15:00Z" }
  }
}
```

The console does this with **Revoke active sessions**. The real workload gets new credentials and carries on. The thief's copy is dead. If the hole is still open they will steal the new ones, so close it.

**A server**

1. Take it out of the load balancer and the scaling group, or it may be terminated for you.
2. Swap its security group for one that allows nothing in or out. A connection that is already open can survive the swap, so check, and use a network ACL if you must cut it.
3. Capture memory, if you have the tools ready.
4. Snapshot the disks.
5. End its role's sessions.
6. Leave it running and isolated.

## Order of loss

Collect first what disappears first:

1. memory, running programs, open connections
2. temporary files, and containers that will be replaced
3. disks
4. logs with short retention
5. logs in the archive

Copy evidence to a separate account and write down who handled it and when.

## The second door

Attackers expect to be found, so they make other ways in early. Search CloudTrail for everything the identity did, and look especially for:

| They may have | Look for |
|---|---|
| Made a new identity | `CreateUser`, `CreateAccessKey`, `CreateRole`, `CreateLoginProfile` |
| Let an outside account in | `UpdateAssumeRolePolicy`, bucket and key policies |
| Given themselves more | `AttachRolePolicy`, `PutUserPolicy` |
| Left something running | Functions, schedules, servers in Regions you never use |
| Changed what you will deploy | Images, pipelines, templates |

Then remove everything **together**. Remove one at a time and they watch you do it and make another.

## Coming back

Before you restore, you need three things: how they got in, proof that this is closed, and something clean to restore from. Build it again from known code and not from a snapshot of a machine they owned. Watch closely for a few weeks.

## People

The technical part is half of it.

- **One person leads.** They decide and coordinate, and do not type commands.
- **One person writes** a timeline: what was known, what was done, when.
- **Use a channel the attacker cannot read.** If they own your single sign-on, they may be reading your chat.
- **Know who to tell.** Lawyers, customers, regulators, insurers. Some have deadlines. Under the GDPR it is 72 hours after becoming aware.

## Preparation decides it

All of this is hard to invent at night. Settle beforehand:

- a responder role in every account, tested, that does not depend on your normal login
- logs on, data events included, with enough retention
- a forensics account, and an isolation security group in every VPC
- short runbooks for the likely cases: leaked key, compromised server, public bucket, lost laptop
- who may take a system offline, and their deputy

Then practise. Twice a year, sit down with a story and ask "what would you do now, and can you?" Really log in with the responder role. The gaps show within an hour.

## Afterwards

Write what happened without blaming anybody. People who fear blame hide details, and the details are what you need. Each finding becomes a change with an owner and a date. The best question is "what would have let us notice a week earlier?"
