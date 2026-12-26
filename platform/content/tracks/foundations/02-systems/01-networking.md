---
title: Networks, DNS and TLS
level: beginner
needs: [basics.linux-git-http]
summary: |
  Almost every attack and defence happens over a network. An address finds a machine, a port finds
  a service on it, and DNS turns names into addresses. TLS protects what travels between the two
  ends and checks which server answered. A firewall decides what may reach what. Knowing what
  each of these does, and does not do, is the start of reasoning about exposure.
sheets: [Transport_Layer_Security_Cheat_Sheet.md, Network_Segmentation_Cheat_Sheet.md]
resources:
  - {title: "What is a domain name", url: "https://developer.mozilla.org/en-US/docs/Learn_web_development/Howto/Web_mechanics/What_is_a_domain_name", type: doc, source: MDN}
  - {title: "Transport Layer Security", url: "https://developer.mozilla.org/en-US/docs/Web/Security/Transport_Layer_Security", type: doc, source: MDN}
  - {title: "Nmap reference guide", url: "https://nmap.org/book/man.html", type: tool, source: nmap.org}
opener: >-
  A database server has a public IP address, and the team says it is fine because it needs a password. What would
  you want to know?
ideas:
  - id: address-and-port
    title: Finding a service
    idea: >-
      An IP address identifies a machine on a network and a port identifies a service on it. A service listening
      on a reachable port can be attacked, whether or not anyone knows it is there.
  - id: dns
    title: From a name to a number
    idea: >-
      DNS translates names into addresses. Whoever controls a record controls where users are sent, and a record
      left pointing at something you no longer own can be taken over.
  - id: tls
    title: What the padlock promises
    idea: >-
      TLS encrypts traffic, detects changes to it and checks the server's certificate against the name asked for.
      It says nothing about whether the server itself is honest or secure.
  - id: reachability
    title: Who can knock at all
    idea: >-
      Firewalls and network rules limit which sources reach which ports. Deny by default and open only what is
      needed, so a weak password or an unpatched service is not exposed to everyone.
checks:
  - q: What does a port identify?
    a: Which service on a machine a connection is for. HTTPS uses 443 by default and SSH uses 22.
  - q: What does TLS give you, and what does it not?
    a: >-
      Confidentiality, integrity and authentication of the server in transit. It does not make the server
      trustworthy or protect data once it has arrived.
  - q: Why does a forgotten DNS record matter?
    a: If it points at a resource you have given up, someone else may claim that resource and serve content under your name.
boss:
  questions:
    - ideas: [address-and-port, reachability]
      q: >-
        A scan shows a server with ports 22, 443 and 5432 open to the internet. It hosts a web application and its
        database. What do you change and why?
      rubric:
        - Only 443 needs to be open to everyone
        - The database port 5432 should be reachable only from the application
        - SSH on 22 should be limited to known sources or reached through a controlled path
        - Deny by default, so new services are not exposed by accident
      followups:
        - The database has a strong password. Why still close the port?
    - ideas: [tls]
      q: >-
        A developer turns off certificate verification because a call to an internal service was failing. What has
        been lost, and what should they do instead?
      rubric:
        - The client no longer knows which server it is talking to
        - Someone in the path can impersonate the service and read or change the traffic
        - Fix the certificate or trust the internal certificate authority rather than disable the check
      followups:
        - The traffic is still encrypted. Why is that not enough?
    - ideas: [dns]
      q: >-
        A subdomain still points to a hosting service your company stopped using. What could happen, and how do you
        prevent it in future?
      rubric:
        - Someone else may register the abandoned resource and serve content on your subdomain
        - Visitors trust it because the name is yours, which helps phishing and cookie theft
        - Remove the record, and make removing records part of retiring a service
      followups:
        - How would you find other records like this?
---
## Addresses and ports

An **IP address** identifies a machine on a network. A **port** identifies a service on that machine: 22 for SSH, 443 for HTTPS, 5432 for PostgreSQL. A service is **listening** when it accepts connections on a port.

```
ss -tlnp                     # what is listening on this machine
curl -v https://example.com  # watch the name lookup, the connection and the TLS handshake
```

Only scan systems you own or have written permission to test.

## DNS

DNS turns `app.example.com` into an address. Records are configuration that decides where your users go, so who may change them matters. A record that points at a cloud resource you have deleted is a **dangling record**, and whoever claims that resource answers under your name.

## TLS

TLS gives a connection three things: nobody in between can read it, changes to it are detected, and the client can check the server holds a certificate for the name it asked for. Turning verification off keeps the encryption and throws away the knowledge of who is on the other end.

TLS protects data **in transit** only. A phishing site can have a valid certificate for its own name.

## Who can reach what

A firewall, or a cloud security group, allows or refuses connections by source, destination and port. Start from **deny everything**, then open what is needed. Separating parts into network segments means a compromised web server cannot simply reach every database.
