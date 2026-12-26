---
title: VPCs and security groups
level: beginner
needs: [foundations.threat-modeling-cloud]
summary: |
  A VPC is your private network in AWS, divided into subnets. A subnet is public if its route
  table sends traffic to an internet gateway and private if it does not. Security groups are
  stateful firewalls attached to resources and are the main control. Network ACLs are stateless
  rules on a subnet and are a coarse second layer. Good designs keep almost everything private
  and let security groups reference each other instead of IP ranges.
resources:
  - {title: "Control traffic to resources using security groups", url: "https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html", type: doc, source: AWS}
  - {title: "Control subnet traffic with network ACLs", url: "https://docs.aws.amazon.com/vpc/latest/userguide/vpc-network-acls.html", type: doc, source: AWS}
  - {title: "VPC Flow Logs", url: "https://docs.aws.amazon.com/vpc/latest/userguide/flow-logs.html", type: doc, source: AWS}
opener: >-
  You move a database into a private subnet. A colleague says that now nobody can attack it, so its firewall
  rules can stay as they are. What do you think?
ideas:
  - id: route-makes-public
    title: What makes a subnet public
    idea: >-
      Its route table, and nothing else. A route to an internet gateway makes it public. A resource there also
      needs a public address before anyone outside can reach it.
  - id: private-not-safe
    title: What private does not protect you from
    idea: >-
      A private subnet keeps the internet from starting a connection. Everything already inside the network can
      still try, so a compromised server next door is stopped by rules and not by the subnet.
  - id: groups-remember
    title: How a security group thinks
    idea: >-
      It only allows, and it remembers connections, so replies come back without a rule. What no rule allows is
      refused.
  - id: name-the-group
    title: Who to name in a rule
    idea: >-
      Name the security group of the caller, not a range of addresses. The rule then follows the servers as they
      come and go and says what you meant: the application may reach the database.
  - id: acl-second-layer
    title: What network ACLs are good for
    idea: >-
      They guard a whole subnet, can deny, and forget each packet, so replies need their own rule. Use them for
      blunt cases such as blocking a range, and leave the daily work to security groups.
  - id: no-open-admin
    title: Reaching a server without opening it
    idea: >-
      Nothing needs SSH open to the world. Session Manager gives a shell through AWS itself, with IAM deciding
      who and a record of it, and the server needs no way in.
checks:
  - q: What makes a subnet public?
    a: Its route table has a route to an internet gateway. A resource there also needs a public IP to be reachable.
  - q: What does stateful mean for a security group?
    a: >-
      Return traffic for an allowed connection is allowed automatically. A network ACL is stateless, so
      both directions need rules, including ephemeral ports.
  - q: Can a security group have a deny rule?
    a: No. Security groups only allow. Network ACLs support both allow and deny rules.
boss:
  questions:
    - ideas: [groups-remember, acl-second-layer, name-the-group]
      q: Compare security groups and network ACLs. When would you use each?
      rubric:
        - Security groups are stateful, attached to network interfaces, and only have allow rules
        - Network ACLs are stateless, attached to subnets, evaluated in rule order, and can deny
        - Security groups are the primary control, with rules that can reference other security groups
        - Network ACLs suit coarse subnet-wide rules such as blocking a known bad range
      followups:
        - Why do stateless rules make network ACLs error-prone?
    - ideas: [no-open-admin]
      q: An engineer opens SSH on port 22 to 0.0.0.0/0 on a production instance to debug. What is the risk and what do you offer instead?
      rubric:
        - The port is exposed to constant internet-wide scanning and credential attacks
        - The instance should not need a public IP or inbound management port at all
        - Offer Systems Manager Session Manager or a similar brokered access path with IAM authorization and logging
        - Prevent recurrence with a guardrail such as a Config rule or SCP-backed control on open management ports
      followups:
        - What does Session Manager give you for audit that SSH does not?
    - ideas: [private-not-safe]
      q: What do VPC Flow Logs record, what do they not record, and how are they useful in an investigation?
      rubric:
        - They record metadata about IP traffic such as source, destination, ports, protocol, bytes and accept or reject
        - They do not record packet contents
        - They help identify unexpected connections, lateral movement, and data volume leaving the network
      followups:
        - A flow log shows REJECT records to a database port from an app subnet. What might that mean?
    - ideas: [route-makes-public, private-not-safe]
      q: >-
        A scan reports that a database is reachable from the internet. The team is sure it is not, because it sits in a
        subnet named private-db-a. How do you find out who is right, and what do you check?
      rubric:
        - The name means nothing, so look at the subnet's route table for a route to an internet gateway
        - Check whether the database has a public address
        - Check whether its security group allows inbound traffic from outside
        - All of these have to line up for it to be reachable, and removing any one closes it
      followups:
        - Which of the three would you fix first, and why?
    - ideas: [name-the-group, private-not-safe]
      q: >-
        The rule on the orders database allows port 5432 from 10.0.0.0/16, which is the whole VPC. The team says that is
        internal only. What is the risk, and what should the rule say?
      rubric:
        - Any compromised resource in the VPC can open a connection to the database, including ones that have no reason to
        - It relies on every workload in the network being trustworthy
        - Allow only the security group of the application servers as the source
        - The rule then follows those servers when they scale or change address
      followups:
        - A nightly reporting job also needs access. How do you add it?
    - move: spot
      ideas: [name-the-group, no-open-admin, private-not-safe]
      q: >-
        This Terraform sets the inbound rules for a web application. Visitors come through the load balancer, and engineers
        use Session Manager when they need a shell. Mark the rules that let in more than that.
      exhibit:
        title: security_groups.tf
        language: hcl
        text: |
          resource "aws_vpc_security_group_ingress_rule" "lb_https" {
            security_group_id = aws_security_group.lb.id
            cidr_ipv4         = "0.0.0.0/0"
            ip_protocol       = "tcp"
            from_port         = 443
            to_port           = 443
          }
          resource "aws_vpc_security_group_ingress_rule" "app_from_lb" {
            security_group_id = aws_security_group.app.id
            cidr_ipv4         = "0.0.0.0/0" # the load balancer
            ip_protocol       = "tcp"
            from_port         = 8080
            to_port           = 8080
          }
          resource "aws_vpc_security_group_ingress_rule" "app_debug" {
            security_group_id = aws_security_group.app.id
            cidr_ipv4         = "10.0.0.0/8" # office VPN
            ip_protocol       = "tcp"
            from_port         = 22
            to_port           = 22
          }
          resource "aws_vpc_security_group_ingress_rule" "db_from_app" {
            security_group_id            = aws_security_group.db.id
            referenced_security_group_id = aws_security_group.app.id
            ip_protocol                  = "tcp"
            from_port                    = 5432
            to_port                      = 5432
          }
      problems:
        - find: 'cidr_ipv4         = "0.0.0.0/0" # the load balancer'
          why: >-
            The comment says load balancer and the rule says everyone. It should reference the load balancer's security group,
            as the database rule does with the application's.
        - find: |-
            cidr_ipv4         = "10.0.0.0/8" # office VPN
              ip_protocol       = "tcp"
              from_port         = 22
              to_port           = 22
          why: >-
            SSH is open to a very wide private range and nobody needs it, because engineers use Session Manager. Remove the
            rule.
---
## The pieces

A **VPC** is a private network in one AWS Region. You cut it into **subnets**, each in one Availability Zone, and place resources in them.

| Piece | What it does |
|---|---|
| Route table | Says where traffic leaving a subnet goes |
| Internet gateway | Connects the VPC to the internet, both ways |
| NAT gateway | Lets private resources open connections out, and lets nobody open one in |
| Security group | Firewall on a resource |
| Network ACL | Firewall on a subnet |

## Public and private

A subnet is **public** when its route table has a route to an internet gateway. That is the whole definition. The name on the subnet proves nothing.

For the internet to reach a resource, several things have to line up:

1. The subnet has a route to an internet gateway.
2. The resource has a public IP address.
3. Its security group allows the traffic.
4. The network ACL allows it, in both directions.

This is useful in both directions. To investigate an exposure, check all four. To close one, break any of them, and prefer to break more than one.

Only things that must accept traffic from the internet belong in a public subnet, and that is usually just a load balancer. Application servers and databases belong in private ones.

## Security groups

A security group is a set of rules attached to a resource.

- **Allow only.** There are no deny rules. If no rule allows it, it is refused.
- **Stateful.** When a connection is allowed, its replies are too. You never write a rule for return traffic.
- **All rules count.** If a resource has several groups, a connection is allowed when any rule in any of them allows it. One loose group undoes the others.

The best habit is to use **another security group as the source**.

```
load balancer group   allows 443 from the internet
application group     allows 8080 from the load balancer group
database group        allows 5432 from the application group
```

These rules describe the design. They keep working when servers are replaced or added, and someone reading them later can see what was intended. A rule that allows `10.0.0.0/16` says only "anything in here", which is what an attacker who has one server wants to read.

Be careful with the **default security group**. It allows all traffic between its members and all traffic out. Resources land in it when nobody chooses another, and then they can all reach each other. Remove its rules and leave it unused.

## Network ACLs

A network ACL guards a whole subnet.

| | Security group | Network ACL |
|---|---|---|
| Applies to | A resource | A subnet |
| Rules | Allow only | Allow and deny |
| Remembers connections | Yes | No |
| Order | All rules together | By number, and the first match decides |

Because a network ACL does not remember connections, replies need their own rule. A client picks a random high port for its side of the connection, so you end up allowing a wide range of ports for replies. That is easy to get wrong, and the failures are confusing.

Leave network ACLs simple. They earn their place when you need a **deny**, such as shutting out one range during an attack, or a blunt rule for a whole subnet.

## What neither of them sees

Security groups and network ACLs do not filter traffic to the DNS resolver that AWS provides, or to the instance metadata service. Two well-known attacker favourites pass straight by them: data smuggled out in DNS queries, and role credentials read from the metadata service. Those need their own controls, in Egress control and in the Compute module.

## Private does not mean safe

A private subnet stops strangers from opening a connection. It does nothing about:

- a compromised server inside the same network,
- a stolen role used against AWS APIs, which do not go through your subnets at all,
- connections your own servers open to the outside.

So the rules between private resources matter as much as the ones at the edge.

## Reaching servers

Opening SSH or RDP to the internet invites constant scanning and password guessing. Even with a VPN in front, you have keys to distribute and take back.

**Session Manager** avoids this. An agent on the instance connects out to AWS, and engineers open a session through the AWS API. No inbound rule and no public address are needed, IAM decides who may connect, CloudTrail records that they did, and the session itself can be logged.

## Guardrails

Mistakes will be made, so set limits above them:

- **VPC Block Public Access** switches off internet gateway traffic for an account in a Region, apart from the VPCs or subnets you exclude.
- **AWS Config** or Security Hub flags groups that open management ports.
- Checks on infrastructure code catch the rule before it is deployed.

## Seeing what happened

**VPC Flow Logs** record who talked to whom: addresses, ports, protocol, bytes, and whether it was accepted or rejected. They never hold the contents. They also leave out queries to the AWS resolver and traffic to the metadata service, so turn on Resolver query logging if you want to see DNS.

A burst of `REJECT` lines from an application server to ports it never uses is worth a look. It may be a wrong setting. It may be someone feeling their way around.

## In a review

1. Which subnets route to an internet gateway, and what is in them?
2. Which groups allow `0.0.0.0/0`, on which ports, and why?
3. Do the rules between tiers name groups or address ranges?
4. How do engineers reach a server, and is it recorded?
