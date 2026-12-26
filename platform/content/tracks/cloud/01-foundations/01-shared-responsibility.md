---
title: Shared responsibility
level: beginner
needs: []
summary: |
  AWS secures the cloud itself: data centers, hardware, the hypervisor and the software that runs
  its managed services. You secure what you put in the cloud: identities and permissions, network
  rules, operating systems you run, your data and your application. Where the line sits depends
  on the service. With EC2 you patch the operating system. With a managed service like RDS or
  Lambda, AWS takes on more, but configuration, access and data always stay with you.
sheets: [Secure_Cloud_Architecture_Cheat_Sheet.md]
resources:
  - {title: "Shared responsibility model", url: "https://aws.amazon.com/compliance/shared-responsibility-model/", type: doc, source: AWS}
  - {title: "Security pillar, AWS Well-Architected Framework", url: "https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/welcome.html", type: doc, source: AWS}
  - {title: "flaws.cloud, a walkthrough of common AWS mistakes", url: "http://flaws.cloud/", type: lab, source: Scott Piper}
  - {title: "Cloud matrix, MITRE ATT&CK", url: "https://attack.mitre.org/matrices/enterprise/cloud/", type: doc, source: MITRE}
opener: >-
  A company moves its customer database to a managed service on AWS. Soon after, a stranger downloads all of it.
  AWS says its own systems worked perfectly. How can both be true?
ideas:
  - id: two-halves
    title: Who secures what
    idea: >-
      AWS secures the cloud itself: buildings, hardware, the hypervisor and the software behind managed
      services. You secure what you put in it and how you configure it.
  - id: line-moves
    title: What changes from one service to another
    idea: >-
      The more managed a service is, the more AWS patches and runs. On EC2 the guest operating system is yours
      to patch. On RDS and Lambda it is not.
  - id: never-moves
    title: What stays yours on every service
    idea: >-
      Who has access, how it is exposed on the network, how the data is protected and your own code are always
      your responsibility, because no provider can know who should read your data.
  - id: config-is-the-vulnerability
    title: How cloud breaches usually happen
    idea: >-
      Most incidents are customer-side: public storage, leaked keys, identities with too much permission. The
      provider worked as designed and the configuration was the hole.
  - id: control-plane
    title: The new door the cloud adds
    idea: >-
      Everything can be created, exposed or deleted through an API. Anyone with the right credentials can do
      that from anywhere, so identity becomes the main perimeter.
checks:
  - q: For an EC2 instance, who patches the guest operating system?
    a: The customer. AWS is responsible for the hypervisor and the hardware underneath it.
  - q: For RDS, what does the customer still own?
    a: >-
      The data, who can connect (network rules and database users), IAM permissions on the instance,
      encryption and backup settings, and parameter choices. AWS patches the engine and the host.
  - q: Why does "the provider is secure" not mean "my workload is secure"?
    a: >-
      Because most cloud incidents come from customer-side configuration: over-broad permissions,
      exposed storage, leaked credentials. Those are outside what the provider controls.
boss:
  questions:
    - ideas: [two-halves, line-moves, never-moves]
      q: Explain the shared responsibility model and how the line moves between EC2, RDS and Lambda.
      rubric:
        - AWS is responsible for security of the cloud, the customer for security in the cloud
        - On EC2 the customer manages the guest operating system, patching and host firewall
        - On RDS and Lambda AWS manages more of the stack, such as the host and runtime or engine patching
        - On every service the customer keeps responsibility for identity, configuration and data
      followups:
        - On Lambda, name something that is still yours to secure.
    - ideas: [line-moves, never-moves, control-plane]
      q: >-
        A company moves a database from a server it ran itself to a managed database service. Which
        security tasks went away, and which are exactly as important as before?
      rubric:
        - Tasks that went away include patching the host and database engine and physical security
        - Access control stays, meaning who can connect and with what privileges
        - Network exposure stays, such as whether the endpoint is publicly reachable
        - Data protection stays, including encryption settings, backups and what data is stored
      followups:
        - What new risk did the move introduce that a self-run server did not have?
    - ideas: [config-is-the-vulnerability]
      q: Most cloud breaches trace back to the customer side of the line. Give two typical causes and the control for each.
      rubric:
        - Names a real customer-side cause such as over-permissive IAM, leaked long-lived credentials or publicly exposed storage
        - Names a second, different cause
        - Gives a fitting control for each, such as least privilege and federation, short-lived credentials, or Block Public Access
      followups:
        - Which of those controls can be enforced so that a mistake is impossible, not just unlikely?
---
## Two halves

AWS states the model as two phrases.

- **Security of the cloud** is AWS's job: the physical facilities, the hardware, the network between data centers, the hypervisor, and the software that implements managed services.
- **Security in the cloud** is your job: everything you configure and everything you store.

## The line moves with the service

| | You run it yourself | EC2 | RDS | Lambda, S3, DynamoDB |
|---|---|---|---|---|
| Physical security | You | AWS | AWS | AWS |
| Host and hypervisor | You | AWS | AWS | AWS |
| Guest OS patching | You | **You** | AWS | AWS |
| Runtime or engine patching | You | You | AWS | AWS |
| Network rules | You | You | You | You |
| Identity and permissions | You | You | You | You |
| Data, encryption choices, backups | You | You | You | You |
| Application code | You | You | You | You |

The bottom four rows never move. No managed service decides who should be allowed to read your data.

## Why this matters

Reviews of public cloud incidents show the same causes again and again, all of them on the customer side:

- Storage that was readable by anyone.
- Access keys committed to a repository or left on a laptop.
- An identity with far more permission than its job needed.
- A management interface reachable from the internet.

The provider's controls were working in each case. The configuration was the vulnerability.

## What changes compared with a data center

Moving to the cloud removes some work and adds a new surface.

- **Removed.** Physical security, hardware lifecycle, hypervisor patching.
- **New.** The **control plane**. Every resource can be created, changed, exposed or deleted through an API call. Whoever holds credentials with the right permissions can do in seconds what used to need physical access. Identity becomes the main perimeter.

## Using the model in practice

When you review a service, ask three questions.

1. What does the provider manage for this service? Read the service's security documentation; do not assume.
2. What configuration is left to me? That list is your review checklist.
3. Which of those settings can I enforce centrally, so that a mistake is prevented instead of detected?

The third question leads into accounts, organizations and guardrails, the next topic.
