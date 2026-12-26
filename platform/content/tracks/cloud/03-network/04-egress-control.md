---
title: Egress control
level: advanced
needs: [network.private-connectivity]
summary: |
  Most networks filter what comes in and allow everything out. Outbound access is what an
  attacker uses to fetch tools, talk to a command and control server and move data out.
  Controlling egress means deciding which destinations workloads may reach and enforcing it
  with restricted security group rules, VPC endpoints, DNS filtering and a firewall that can
  allow by domain. It costs effort to maintain, so it is applied first where the data is most sensitive.
resources:
  - {title: "What is AWS Network Firewall", url: "https://docs.aws.amazon.com/network-firewall/latest/developerguide/what-is-aws-network-firewall.html", type: doc, source: AWS}
  - {title: "Route 53 Resolver DNS Firewall", url: "https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/resolver-dns-firewall.html", type: doc, source: AWS}
  - {title: "Exfiltration, MITRE ATT&CK", url: "https://attack.mitre.org/tactics/TA0010/", type: doc, source: MITRE}
opener: >-
  An attacker has just got code running on one of your servers. You cannot stop that now. Which connections
  going out from that server would you most like to have blocked, and why?
ideas:
  - id: attacker-needs-out
    title: Why the way out matters
    idea: >-
      After breaking in, an attacker usually needs to fetch tools, take orders and carry data away. All three
      are connections your server opens. Block those and many break-ins go nowhere.
  - id: nat-is-not-a-filter
    title: What a NAT gateway does not do
    idea: >-
      It hides private addresses and lets servers open connections to anywhere. It filters nothing. A private
      subnet with a NAT gateway has a wide open way out.
  - id: names-not-addresses
    title: What to put on the allow-list
    idea: >-
      Names. A service keeps its name while its addresses change all the time. A list of ten names is something
      a person can review.
  - id: each-filter-has-a-hole
    title: What each control misses
    idea: >-
      DNS filtering misses connections straight to an address. Name checks on TLS trust what the client claims.
      Allowed sites such as code hosts can carry stolen data too. So use more than one.
  - id: dns-as-a-tunnel
    title: The way out through DNS
    idea: >-
      Data can be hidden in the names a server looks up, and security groups do not filter the built-in
      resolver. DNS Firewall and query logs cover this route.
  - id: start-where-it-hurts
    title: Getting there without breaking everything
    idea: >-
      Begin with the workloads that hold the worst data. Record what they connect to for a while, turn that into
      a list, alert first and block later.
checks:
  - q: Why does a NAT gateway not count as an egress control?
    a: It lets private instances reach any internet destination. It translates addresses and filters nothing.
  - q: Why is filtering by domain name more practical than by IP address for egress?
    a: SaaS and cloud destinations change IP addresses often, while the domain names a workload needs are stable and reviewable.
boss:
  questions:
    - ideas: [attacker-needs-out]
      q: Why does outbound traffic matter to an attacker, and which stages of an attack depend on it?
      rubric:
        - Downloading tools or second-stage payloads after initial compromise
        - Command and control communication
        - Exfiltration of data
        - Blocking or limiting egress can break the attack even after a workload is compromised
      followups:
        - Which of those can still work over DNS alone?
    - ideas: [each-filter-has-a-hole, names-not-addresses]
      q: Describe the options for controlling egress from a VPC, from simplest to strongest.
      rubric:
        - Restrict security group outbound rules and remove default routes where no internet access is needed
        - Use VPC endpoints so AWS service access does not need an internet path
        - DNS Firewall to block or allow-list domains at resolution
        - Network Firewall or a proxy with domain allow-lists, inspecting TLS server names or HTTP hosts
      followups:
        - What is the weakness of filtering on the TLS server name alone?
    - ideas: [start-where-it-hurts]
      q: A team says a domain allow-list for egress is too much operational burden. How do you respond as the security lead?
      rubric:
        - Acknowledges the real maintenance cost and breakage risk
        - Proposes applying it by risk, starting with workloads that hold sensitive data
        - Suggests starting in alert-only mode to build the list from observed traffic
        - Offers cheaper partial controls elsewhere, such as endpoints, DNS filtering and removing internet routes
      followups:
        - How would you measure whether the control is worth what it costs?
    - ideas: [nat-is-not-a-filter, names-not-addresses]
      q: >-
        An architecture document says: our application servers are in private subnets behind a NAT gateway, so they are
        isolated from the internet. What do you write in the margin?
      rubric:
        - The internet cannot open connections to them, and they can open connections to anywhere
        - A NAT gateway translates addresses and does not filter
        - An attacker on one of the servers can fetch tools and send out data as if there were no wall
        - Suggests a fix, such as removing the route where it is not needed, using VPC endpoints for AWS services, or a firewall with a list of allowed names
      followups:
        - The servers need two outside services, a payment provider and an email sender. What does your list look like?
    - ideas: [dns-as-a-tunnel, each-filter-has-a-hole]
      q: >-
        A server has no route to the internet. Its logs show thousands of DNS lookups for long random names under one domain
        nobody recognises. What do you suspect, why is it possible, and what do you do?
      rubric:
        - Data or commands are being carried inside the names looked up, which is DNS tunnelling
        - The built-in resolver forwards the query to the attacker's name server, so no internet route is needed on the server
        - Security groups and network ACLs do not filter that resolver, so DNS Firewall is the control
        - Treat the server as compromised, which means isolating it, keeping evidence and finding out what it could read
      followups:
        - Which log would you need to have turned on beforehand?
    - move: spot
      ideas: [each-filter-has-a-hole, names-not-addresses, nat-is-not-a-filter]
      q: >-
        This is the plan for limiting outbound traffic from the service that handles clinic payments. Mark the statements
        that are wrong or that would leave an easy way out.
      exhibit:
        title: Outbound plan, payments service
        language: text
        text: |
          1. The service runs in its own private subnets.
          2. AWS services are reached through VPC endpoints.
          3. Endpoint policies stay at the default, since the path is private.
          4. All other traffic goes through AWS Network Firewall.
          5. The firewall allows api.payments.example and denies the rest.
          6. We match names in the TLS handshake, which a client cannot fake.
          7. DNS Firewall allows the names we use and blocks the rest.
          8. Port 53 to outside resolvers is open in case ours fails.
          9. Blocked connections raise an alert to the on-call engineer.
          10. The list is reviewed when the service changes.
      problems:
        - find: '3. Endpoint policies stay at the default, since the path is private.'
          why: >-
            The default allows every bucket, including the attacker's. A private path to somebody else's bucket is still a way
            out.
        - find: '6. We match names in the TLS handshake, which a client cannot fake.'
          why: >-
            The client writes that name itself and can claim an allowed one while connecting to another address. The firewall
            should also check that the address really belongs to the name.
        - find: '8. Port 53 to outside resolvers is open in case ours fails.'
          why: >-
            A server that can ask any resolver walks round DNS Firewall, and can tunnel data through it. Only the built-in
            resolver should be reachable.
---
## The forgotten direction

Teams think hard about what may come in and then allow everything out. That suits an attacker, who needs the way out more than the way in.

| Stage | Needs a connection out to |
|---|---|
| Fetch tools | A file host or code site |
| Take orders | A server the attacker controls, called command and control |
| Take the data | Anywhere that accepts an upload |

A server that cannot reach any of those is still compromised, and it is a much smaller problem. It also becomes visible. A payment service trying to reach an unknown host is a clear signal, if somebody is told.

## What does not count

**A NAT gateway** lets private servers open connections to the whole internet. It hides their addresses and filters nothing.

**The default outbound rule** of a security group allows everything. Most teams never change it.

## The options, from simple to strong

**1. Take the route away.** Many workloads talk only to a database and a few AWS services. Give them VPC endpoints and no route to the internet. There is nothing to maintain, and nothing to get wrong later.

**2. Tighten security groups.** Allow out only to the groups and ports that are needed. Good inside your network. Poor for internet services, because the rules take addresses and those change.

**3. DNS Firewall.** Servers normally ask the resolver AWS provides to look up names. DNS Firewall checks each lookup against lists of names. You can block known bad ones, or allow only yours. It is cheap and quick to set up.

**4. Network Firewall or a proxy.** Traffic passes through a device that knows which names are allowed. AWS Network Firewall reads the name from the TLS handshake or the HTTP host header. It can also decrypt traffic for deeper inspection, at a cost in effort, certificates and privacy.

## Why names

Cloud services change addresses constantly, so a list of addresses is out of date within days. Names stay the same. They can also be read by a person: `api.payments.example` in a pull request starts the right conversation, and `203.0.113.40/29` does not.

Keep entries exact. `*.example-cloud.com` may include every customer of that cloud, the attacker among them.

## What each one misses

| Control | Gets past it |
|---|---|
| DNS Firewall | Connecting straight to an address, or asking a different resolver |
| Name in the TLS handshake | The client writes the name, and can claim an allowed one while connecting elsewhere |
| Any allow-list | An allowed site that accepts uploads, such as a code host or file share |

Cover the gaps by combining them. Block DNS to every resolver but the built-in one. Have the firewall check that the address belongs to the name, which Network Firewall can do using names it saw being resolved. Give the most sensitive workloads the shortest lists.

## DNS as a way out

A server with no internet route can usually still look up names. The resolver passes the question on, and in the end it reaches whoever runs that domain. So a server can look up

```
4a6f686e20536d697468.x7.attacker.example
```

and the attacker's name server has received the first part as data. This is **DNS tunnelling**. It is slow and it works.

Security groups and network ACLs do not filter the built-in resolver, and flow logs do not record it. You need DNS Firewall to stop it and Resolver query logging to see it. Watch for many long, random-looking names under one domain.

## Getting there

A sudden block breaks things nobody remembered, and then the project is cancelled. Go step by step.

1. **Choose by damage.** Start with workloads that hold the most sensitive data.
2. **Watch.** Log lookups and connections for a few weeks, including the end of a month.
3. **Write the list.** Ask the owner about each entry. Some will surprise them.
4. **Alert.** Report anything outside the list without blocking it.
5. **Block.** Once the alerts are quiet.
6. **Make changes easy.** Keep the list in the service's own repository and approve changes quickly. A list that takes two weeks to change gets a wildcard.

Do not aim for every workload. Exact lists on the five services that matter, and no internet route for the ones that never needed it, is a very good result.
