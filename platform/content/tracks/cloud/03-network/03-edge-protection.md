---
title: WAF and CloudFront
level: intermediate
needs: [network.vpc-security-groups]
summary: |
  The edge is where internet traffic first meets your application. CloudFront terminates
  connections close to users and hides the origin. AWS WAF inspects HTTP requests and blocks or
  rate-limits them with managed and custom rules. Shield absorbs volumetric DDoS. A WAF reduces
  exposure to known attack patterns and buys time for patching. It is not a substitute for
  fixing the application, and it is bypassed entirely if the origin is reachable directly.
sheets: [Denial_of_Service_Cheat_Sheet.md, HTTP_Headers_Cheat_Sheet.md]
resources:
  - {title: "AWS WAF developer guide", url: "https://docs.aws.amazon.com/waf/latest/developerguide/waf-chapter.html", type: doc, source: AWS}
  - {title: "Restricting access to an S3 origin", url: "https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html", type: doc, source: AWS}
  - {title: "AWS best practices for DDoS resiliency", url: "https://docs.aws.amazon.com/whitepapers/latest/aws-best-practices-ddos-resiliency/aws-best-practices-ddos-resiliency.html", type: paper, source: AWS}
opener: >-
  A new flaw in a library you use is all over the news, and your fix needs two days. A vendor says their web
  firewall already blocks it. What does that buy you, and what would you still worry about?
ideas:
  - id: what-waf-sees
    title: What a web firewall can tell apart
    idea: >-
      It reads requests and matches patterns. It catches known attack strings, floods and simple bots. A request
      to see somebody else's invoice looks perfectly normal to it.
  - id: buys-time
    title: What it is best at
    idea: >-
      Buying time. A rule can block a new exploit within minutes while the real fix is tested. The flaw is still
      there, and attackers reword.
  - id: lock-the-origin
    title: How attackers walk round it
    idea: >-
      They go straight to the server behind it. Everything at the edge counts for nothing if the origin answers
      the whole internet, so let it accept traffic only from your edge.
  - id: count-then-block
    title: Turning on rules without an outage
    idea: >-
      Start in count mode and look at what would have been blocked. Tune out the false alarms and only then
      switch to blocking.
  - id: flood-layers
    title: Which flood goes where
    idea: >-
      Large, dumb floods are absorbed by the edge network. Floods of real-looking requests need rate limits,
      caching and cheaper endpoints, because a few requests to a slow page can hurt as much as millions to a
      fast one.
checks:
  - q: What does a web ACL rate-based rule do?
    a: It counts requests per source over a time window and blocks or challenges sources that exceed a threshold.
  - q: Why must the origin be locked down when you put CloudFront and WAF in front of it?
    a: If the origin accepts traffic directly from the internet, attackers skip the edge and the WAF never sees the request.
boss:
  questions:
    - ideas: [what-waf-sees, buys-time]
      q: What can a WAF realistically protect against, and what can it not?
      rubric:
        - It blocks or rate-limits known attack patterns such as common injection strings, bad bots and request floods
        - It gives virtual patching time when a vulnerability is known but not yet fixed
        - It cannot fix business logic flaws or broken authorization, which look like valid requests
        - Signatures can be evaded, so it complements secure code and does not replace it
      followups:
        - How would you roll out a new managed rule group without blocking real users?
    - ideas: [lock-the-origin]
      q: You put CloudFront and WAF in front of an Application Load Balancer. How do you make sure nobody reaches the load balancer directly?
      rubric:
        - Restrict the load balancer's security group to CloudFront, for example with the CloudFront managed prefix list
        - Add a secret custom header from CloudFront that the load balancer or WAF verifies, or use an equivalent origin verification
        - Without this, attackers who find the origin address bypass the WAF
      followups:
        - How might an attacker discover the origin's address?
    - ideas: [flood-layers]
      q: Describe the layers of DDoS protection for a public web application on AWS.
      rubric:
        - Network and transport layer floods are absorbed by Shield and by the scale of the edge
        - Application layer floods are handled by WAF rate-based rules and caching at CloudFront
        - The architecture itself matters, such as autoscaling, small attack surface and no directly exposed origins
      followups:
        - An attacker sends slow, valid-looking requests to an expensive search endpoint. Which layer helps?
    - ideas: [count-then-block, what-waf-sees]
      q: >-
        On Monday a team turned on a managed rule set in blocking mode. By noon, customers could not upload documents. What
        probably happened, and how should it have been done?
      rubric:
        - Legitimate requests matched a rule, for example file contents that look like code or bodies over the size the firewall inspects
        - Run new rules in count mode first and study which real requests match
        - Adjust the one rule for the one path that needs it, and leave the rest of the set on
        - Then switch to blocking, and keep watching the logs with a quick way back
      followups:
        - The team wants to turn the whole firewall off for the upload path. What do you say?
    - ideas: [flood-layers, what-waf-sees]
      q: >-
        Thousands of addresses each send one login attempt per minute to your site. Your rate limit of 300 requests per
        five minutes per address never triggers. What is going on, and what would help?
      rubric:
        - It is credential stuffing or password spraying spread over many sources to stay under a limit per address
        - Count by something else, such as the username, a client fingerprint or failed logins overall
        - Add friction at the login itself, such as multi-factor authentication, checks against known leaked passwords, or a challenge
        - The firewall helps, and the application has to see which logins failed and react
      followups:
        - What is the downside of locking an account after five failures?
    - move: spot
      ideas: [lock-the-origin, count-then-block]
      q: >-
        CloudFront with a web firewall stands in front of this load balancer. Mark what lets an attacker get past the
        firewall, or lets the firewall see an attack and do nothing.
      exhibit:
        title: edge.tf
        language: hcl
        text: |
          resource "aws_lb" "app" {
            name     = "app"
            internal = false
          }
          resource "aws_vpc_security_group_ingress_rule" "lb" {
            security_group_id = aws_security_group.lb.id
            cidr_ipv4         = "0.0.0.0/0"
            ip_protocol       = "tcp"
            from_port         = 443
            to_port           = 443
          }
          resource "aws_wafv2_web_acl" "edge" {
            name  = "edge"
            scope = "CLOUDFRONT"
            default_action {
              allow {}
            }
            rule {
              name     = "sql-injection"
              priority = 1
              override_action {
                count {} # switch to none after testing, May 2024
              }
              statement {
                managed_rule_group_statement {
                  name        = "AWSManagedRulesSQLiRuleSet"
                  vendor_name = "AWS"
                }
              }
            }
          }
      problems:
        - find: 'cidr_ipv4         = "0.0.0.0/0"'
          why: >-
            Anyone who learns the load balancer's address can call it directly and never meet the firewall. Allow only
            CloudFront, and have the load balancer check a secret header that your distribution adds, or make it private.
        - find: 'count {} # switch to none after testing, May 2024'
          why: >-
            In count mode a match is recorded and let through. Testing was meant to end long ago, so this rule has never
            blocked anything.
---
## What the edge is

The edge is the first place your application meets the internet. On AWS it is usually three services working together.

| Service | Job |
|---|---|
| CloudFront | Answers close to the user, caches, and ends the TLS connection |
| AWS WAF | Reads each HTTP request and allows, blocks, counts or challenges it |
| Shield | Absorbs floods. The standard level is on for everyone, and the advanced level is paid |

## What a web firewall does well

A **web application firewall** (WAF) compares requests with rules. You attach a set of rules, called a web ACL, to CloudFront, a load balancer, an API or a few other things.

- **Managed rules.** AWS and vendors keep lists of known attack patterns.
- **Rate-based rules.** Count requests per address, or per header, cookie or other key, and act when there are too many within a window of one to ten minutes.
- **Your own rules.** Block a country, require a header, or shut one path while you fix it.

Its best use is **virtual patching**. A serious flaw becomes public, your fix needs two days, and a rule can block the known exploit today.

## What it cannot do

A firewall sees requests one at a time and does not know what they mean. These look normal to it:

- a signed-in customer changing `invoice=1041` to `invoice=1042`,
- a coupon used twenty times,
- a login with a password stolen elsewhere,
- an exploit worded in a way the pattern does not cover.

It also reads only the first part of a large body. By default that is 8 KB for a load balancer and 16 KB for CloudFront, and you can raise it to 64 KB. You choose what happens to anything longer. If you let it pass, an attacker can put 20 KB of padding in front of the attack.

So treat the firewall as a layer that lowers noise and buys time. The fix belongs in the application.

## Lock the origin

The server behind CloudFront is the **origin**. If it answers the whole internet, an attacker sends requests there and your firewall never sees them. Origins are found through old DNS records, certificate logs, or scans for a server that gives the same answer as your site.

- **S3 origin.** Keep the bucket private and use origin access control, so that only your distribution can read it.
- **Load balancer, private.** CloudFront can reach a load balancer or an instance in a private subnet through a **VPC origin**. With no public address there is nothing to go round to. Prefer this for new designs.
- **Load balancer, public.** Have CloudFront add a header with a secret value and let the load balancer refuse requests without it. You can also allow only CloudFront's published address list in the security group. The list alone is not enough, because other people's distributions use the same addresses.

Then test it. Call the origin directly from outside and make sure it refuses.

## Turning rules on

Switching a new rule set straight to blocking is how a security team causes an outage. Real customers send strange things: names with apostrophes, documents that contain code, long forms.

1. **Count.** Rules record matches and let everything pass.
2. **Read.** Look at a week of matches. Which are real customers?
3. **Tune.** Exclude the one rule on the one path that gets it wrong. Do not turn off the set.
4. **Block.** Switch over and keep watching.

Step 4 is the one that gets forgotten. A rule left in count mode looks like protection on a dashboard.

## Floods

Denial of service comes in different shapes and different layers answer it.

| Attack | Answered by |
|---|---|
| Huge volumes of junk packets | Shield and the size of the edge network |
| Floods of ordinary requests | Caching, rate-based rules |
| Few requests to something expensive | Limits in the application, faster queries, caching |

The last row is the one a firewall misses. If a search takes three seconds of database time, a handful of clients can use up your database while staying under any sensible rate limit. Make expensive things cheaper, put them behind a login, or limit them on their own.

A serverless backend that scales without limit turns a flood into a bill. Set concurrency limits and billing alerts.

## In a review

1. Can the origin be reached without the edge? Did somebody try?
2. Which rules block and which only count, and since when?
3. What happens to a body that is too large to inspect?
4. Which endpoint is the most expensive to call, and what limits it?
5. Who looks at the blocked requests, and how do they undo a bad rule at night?
