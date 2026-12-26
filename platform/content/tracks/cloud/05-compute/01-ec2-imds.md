---
title: EC2 metadata (IMDS)
level: intermediate
needs: [network.vpc-security-groups, iam.roles-and-sts]
summary: |
  An EC2 instance gets its role credentials from the instance metadata service at a link-local
  address. With IMDSv1 a simple GET returns them, so a server-side request forgery bug in an
  application can hand an attacker the instance's credentials. IMDSv2 requires a session token
  obtained with a PUT request, which defeats most SSRF. Beyond that, EC2 security is patching,
  hardened images, no inbound management ports, and a narrowly scoped instance role.
sheets: [Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md]
resources:
  - {title: "Use the Instance Metadata Service to access instance metadata", url: "https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-instance-metadata-service.html", type: doc, source: AWS}
  - {title: "AWS Systems Manager Session Manager", url: "https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager.html", type: doc, source: AWS}
  - {title: "Server-Side Request Forgery Prevention Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html", type: doc, source: OWASP}
opener: >-
  Your web app has a feature that fetches a picture from any address the user types in. It runs on an EC2
  instance that has a role. Can you think of an address you would not want it to fetch?
ideas:
  - id: metadata-hands-out-keys
    title: What answers at 169.254.169.254
    idea: >-
      The instance metadata service. Any process on the instance can ask it for the role's temporary
      credentials. It does not know which process is asking, or on whose behalf.
  - id: ssrf-borrows-the-server
    title: How an outsider reaches it
    idea: >-
      Through your application. If a user can choose the address the server fetches, the server asks on their
      behalf, and the answer may be credentials they can use from anywhere.
  - id: v2-needs-a-put
    title: Why version 2 stops most of that
    idea: >-
      It wants a token first, fetched with a PUT and sent back in a header. A flaw that only lets someone choose
      an address cannot do either.
  - id: enforce-from-above
    title: Making sure nobody uses version 1
    idea: >-
      Require version 2 on the instance, in the image, and as the account default, and deny launches without it
      in policy. Look at the metric for version 1 calls first, so nothing breaks.
  - id: replace-not-repair
    title: Keeping servers healthy
    idea: >-
      Build a patched image, start new servers from it, and retire the old ones. Servers nobody logs in to do
      not drift, and one that looks odd can be set aside for study.
checks:
  - q: What does IMDSv2 require that IMDSv1 does not?
    a: A session token, obtained with a PUT request, sent as a header on each metadata request.
  - q: Why does that stop most SSRF attacks?
    a: Typical SSRF lets an attacker control a URL for a GET request. It rarely lets them send a PUT with a custom header and then reuse the response.
boss:
  questions:
    - ideas: [ssrf-borrows-the-server, metadata-hands-out-keys, v2-needs-a-put]
      q: Explain how an SSRF vulnerability leads to stolen AWS credentials, and how IMDSv2 changes that.
      rubric:
        - The application can be made to request a URL the attacker chooses, including the metadata service address
        - With IMDSv1 a plain GET returns the instance role's temporary credentials
        - IMDSv2 needs a token from a PUT request and a header, which simple SSRF cannot produce
        - IMDSv2 also uses a hop limit that keeps the token from travelling beyond the instance
      followups:
        - How would you enforce IMDSv2 across an organization, not just on one instance?
    - ideas: [replace-not-repair]
      q: How should engineers get shell access to production EC2 instances?
      rubric:
        - Through a brokered service such as Session Manager, with no inbound SSH port or public IP
        - Access is authorized with IAM and can require MFA
        - Sessions are logged for audit
        - No shared SSH keys to manage or leak
      followups:
        - Better still, how do you reduce the need for shell access at all?
    - ideas: [replace-not-repair]
      q: What does a good patching and image strategy for an EC2 fleet look like?
      rubric:
        - Build hardened base images and replace instances from new images instead of patching in place where possible
        - Automate patching for long-lived instances and track compliance
        - Scan for vulnerabilities continuously, for example with Inspector
        - Prioritise by exposure and exploitability, not only by severity score
      followups:
        - What is the advantage of immutable instances for incident response?
    - ideas: [enforce-from-above, v2-needs-a-put]
      q: >-
        You have 400 instances in 30 accounts, and some still allow version 1 of the metadata service. Get to a state where
        version 1 cannot be used at all, without an outage.
      rubric:
        - Find who still uses version 1 first, from the CloudWatch metric for calls without a token, and update that software
        - Make version 2 the default for new launches, in the images and as the account setting
        - Switch existing instances over, starting with those that make no version 1 calls
        - Enforce it with an organization policy that refuses launches without it or refuses credentials obtained through version 1
      followups:
        - A vendor's appliance only works with version 1. What now?
    - ideas: [metadata-hands-out-keys, ssrf-borrows-the-server]
      q: >-
        A developer blocks the address 169.254.169.254 in the code that fetches pictures and says the problem is solved. Do
        you agree?
      rubric:
        - No, because the same address can be written in other ways, or reached through a redirect or a name that resolves to it
        - Other internal services are still reachable through the same flaw
        - Better to allow only known hosts, check the address after resolving the name, and not follow redirects blindly
        - Require IMDSv2 and keep the role narrow, so that a mistake here costs less
      followups:
        - Users really do need to fetch pictures from any site. What design would you suggest?
    - move: spot
      ideas: [v2-needs-a-put, replace-not-repair, metadata-hands-out-keys]
      q: >-
        This template launches the servers that make thumbnails of uploaded pictures. They read and write one bucket. Mark the
        settings that would help an attacker who finds a flaw in the application.
      exhibit:
        title: thumbnails.tf
        language: hcl
        text: |
          resource "aws_launch_template" "thumbnails" {
            name          = "thumbnails"
            image_id      = var.hardened_image_id
            instance_type = "m7i.large"
            iam_instance_profile {
              name = "administrator"
            }
            metadata_options {
              http_endpoint = "enabled"
              http_tokens   = "optional"
            }
            network_interfaces {
              associate_public_ip_address = true
              security_groups             = [aws_security_group.app.id]
            }
            block_device_mappings {
              device_name = "/dev/xvda"
              ebs {
                encrypted = true
              }
            }
            monitoring {
              enabled = true
            }
          }
      problems:
        - find: 'name = "administrator"'
          why: >-
            The servers get an administrator's role to handle one bucket. Whoever steals these credentials owns the account.
        - find: 'http_tokens   = "optional"'
          why: >-
            Optional means version 1 still works, so a simple request forgery returns the credentials. It should be "required".
        - find: 'associate_public_ip_address = true'
          why: >-
            Servers behind a load balancer or a queue need no public address. This gives an attacker something to reach directly.
---
## What you own

With EC2, AWS looks after the building, the hardware and the hypervisor. You look after everything from the operating system up: patches, open ports, software, and the role you attach.

## The metadata service

Every instance can ask a special address, `169.254.169.254`, about itself. That is how software learns its Region, its settings and, most usefully, the **temporary credentials of its role**. No key has to be stored on the machine.

The service answers whoever asks from inside the instance. It cannot tell your application from malware, or from your application being tricked.

## How an outsider asks

Suppose a feature fetches an image from an address the user supplies. The user supplies the metadata address. Your server fetches it and may show the result.

This is **server-side request forgery** (SSRF): making a server send requests for you, from where it stands. With version 1 of the metadata service, one plain request returned working credentials. Large breaches have happened this way.

## Version 2

IMDSv2 adds a step.

```
PUT  /latest/api/token        with a header saying how long it should last
     → a token
GET  /latest/meta-data/...    with the token in a header
     → the data
```

An attacker who controls only the address of a GET request can do neither step. Two more details help:

- Token requests with an `X-Forwarded-For` header are refused, which defeats many open proxies.
- The answer to the token request may travel only one network hop by default, so it does not leave the machine. Containers can need two.

It is no cure. If an attacker can run code on the server, they can do both steps like any program. So:

1. Require version 2.
2. Give the role only what the application needs.
3. Fix the flaw in the application.

## Requiring it everywhere

| Where | What to set |
|---|---|
| Instance or launch template | `HttpTokens = required` |
| Image | Mark it as version 2 only |
| Account, per Region | Make version 2 the default, or enforce it |
| Organization | A declarative policy, or an SCP on `ec2:MetadataHttpTokens` for launches |
| Roles | Deny requests whose credentials came through version 1, with `ec2:RoleDelivery` |

Find the stragglers before you enforce. CloudWatch has a metric, `MetadataNoToken`, that counts version 1 calls. When it stays at zero for a few weeks, switch.

## Getting in

Nobody should need SSH open to the internet. Session Manager gives a shell without an open port, decides access with IAM, and records it. The Network module covers this.

Better still, make logging in rare. If an engineer needs a shell every week, some log, metric or tool is missing.

## Replace, don't repair

There are two ways to keep a fleet patched.

| | Patch in place | Replace |
|---|---|---|
| How | Update each running server | Build a new image, start new servers, retire the old |
| Drift | Each server slowly becomes unique | All are the same |
| Going back | Hard | Start the old image |
| After a break-in | Is this file supposed to be here? | Anything that differs from the image is suspicious |

Replacing suits anything that sits behind a load balancer. For servers that must live long, such as some databases, automate patching with Systems Manager and track which ones fall behind.

**Hardened images** start small: few packages, no default accounts, disk encrypted, logging in place, version 2 required. Rebuild them on a schedule even when nothing changed, because patches arrive whether or not you do.

## What to patch first

Scanners such as Amazon Inspector will list thousands of findings. Order them by three questions:

1. Can an attacker reach it from where they are likely to be?
2. Is it being exploited in the real world?
3. What does this machine's role open up?

A medium finding on an exposed server with a powerful role comes before a critical one on a test machine with none.

## In a review

1. Are any instances still accepting version 1, and who is using it?
2. What can the role do, and what does the application actually use?
3. Does the instance need a public address?
4. How old is the image, and how long would it take to replace every server?
