---
title: VPC endpoints
level: intermediate
needs: [network.vpc-security-groups]
summary: |
  By default a workload reaches AWS services such as S3 over public endpoints, which needs a
  path to the internet. VPC endpoints give private access instead. Gateway endpoints serve S3
  and DynamoDB through route tables, and interface endpoints (PrivateLink) put a private IP for
  a service in your subnet. Endpoint policies and the aws:SourceVpce condition turn the
  endpoint into a data perimeter control, so data can only be reached from your network.
resources:
  - {title: "What is AWS PrivateLink", url: "https://docs.aws.amazon.com/vpc/latest/privatelink/what-is-privatelink.html", type: doc, source: AWS}
  - {title: "Gateway endpoints", url: "https://docs.aws.amazon.com/vpc/latest/privatelink/gateway-endpoints.html", type: doc, source: AWS}
  - {title: "Building a data perimeter on AWS", url: "https://docs.aws.amazon.com/whitepapers/latest/building-a-data-perimeter-on-aws/building-a-data-perimeter-on-aws.html", type: paper, source: AWS}
opener: >-
  Your servers sit in private subnets and read files from S3 through a NAT gateway. It works. A colleague wants
  to add an S3 endpoint to the network. What could you gain?
ideas:
  - id: two-endpoints
    title: Two ways to reach AWS privately
    idea: >-
      A gateway endpoint is an entry in the route table, for S3 and DynamoDB only, and costs nothing extra. An
      interface endpoint is a private address in your subnet and works for most services, for a fee.
  - id: door-has-policy
    title: What the endpoint itself can refuse
    idea: >-
      An endpoint has its own policy, and by default it lets everything through. Limit it to your own buckets,
      or a stolen server can use your private route to copy data to the attacker's bucket.
  - id: tie-data-to-network
    title: Making stolen credentials useless elsewhere
    idea: >-
      A bucket policy can refuse requests that did not come through your endpoint. Credentials taken from a
      server then fail on the attacker's own machine.
  - id: perimeter
    title: The three questions of a data perimeter
    idea: >-
      Is this one of our identities, is this one of our resources, and is this one of our networks? Each
      question gets its own policy, and together they catch what one alone would miss.
  - id: deny-breaks-things
    title: What a broad deny breaks
    idea: >-
      AWS services acting for you, the console and your own administrators may not come through the endpoint.
      Find them in CloudTrail first, write them in as exceptions, and only then enforce.
checks:
  - q: What is the difference between a gateway endpoint and an interface endpoint?
    a: >-
      A gateway endpoint is a route table target and exists for S3 and DynamoDB. An interface endpoint
      is a network interface with a private IP in your subnet, powered by PrivateLink, and exists for most services.
  - q: What does a VPC endpoint policy control?
    a: Which principals, actions and resources can be used through that endpoint.
boss:
  questions:
    - ideas: [two-endpoints, door-has-policy, tie-data-to-network]
      q: Why would you use a VPC endpoint for S3 when a NAT gateway already gives private subnets access to it?
      rubric:
        - Traffic stays on the AWS network and no internet path is required
        - An endpoint policy can restrict which buckets and principals are usable from the VPC
        - Bucket policies can require the endpoint with aws SourceVpce, tying data access to your network
        - It removes NAT as a general exfiltration path and reduces NAT cost for that traffic
      followups:
        - Without an endpoint policy, what could a compromised instance do through the endpoint?
    - ideas: [perimeter]
      q: Explain what a data perimeter is and the three kinds of control it combines.
      rubric:
        - The goal is that only trusted identities access trusted resources from expected networks
        - Identity controls, such as limiting resources to principals in your organization
        - Resource controls, such as limiting your identities to resources your organization owns
        - Network controls, such as requiring requests to come through your VPC endpoints
      followups:
        - Which exfiltration technique does restricting your identities to your own resources stop?
    - ideas: [deny-breaks-things]
      q: A bucket policy denies all requests unless aws SourceVpce matches your endpoint. What breaks, and how do you handle it?
      rubric:
        - Access from the console, from other accounts or from AWS services acting on your behalf may be denied
        - Legitimate paths have to be listed as exceptions, for example specific roles or service principals
        - Test the policy before enforcing it, for example by reviewing CloudTrail for callers that would be blocked
      followups:
        - Why write this as a deny with exceptions instead of an allow?
    - ideas: [door-has-policy, perimeter]
      q: >-
        A private subnet has no internet route at all, only an S3 gateway endpoint with the default policy. An attacker
        controls one server in it. Can they get your data out? How?
      rubric:
        - Yes, because the default endpoint policy allows any bucket, including one in the attacker's account
        - They can copy data to their own bucket using credentials they brought with them
        - Your own identity policies do not stop it, because the attacker is not using your identity
        - An endpoint policy that allows only your organization's buckets or principals closes this route
      followups:
        - Your servers also download packages from a vendor's public bucket. What do you do about it?
    - ideas: [tie-data-to-network, deny-breaks-things]
      q: >-
        Someone leaks the temporary credentials of an application's role in a public issue. The role can read a bucket of
        customer files. What decides whether a stranger can read them, and how would you have limited it beforehand?
      rubric:
        - The credentials work from anywhere until they expire, unless a policy ties them to your network
        - A condition on the bucket or the role that requires your VPC or endpoint makes them fail from outside
        - Use a deny, so that no other policy can allow the request anyway
        - It does not help if the attacker works from inside your network, so narrow permissions still matter
      followups:
        - What would you do in the first ten minutes after the leak?
    - move: repair
      ideas: [tie-data-to-network, deny-breaks-things]
      q: >-
        This bucket holds clinic exports. Only requests that come through the endpoint vpce-0a1b2c3d should work, apart from
        the role break-glass, which must be able to read from anywhere in an emergency. As written, the policy does the
        opposite. Fix it.
      policy: resource
      exhibit:
        title: Bucket policy for acme-exports
        language: json
        text: |
          {
            "Version": "2012-10-17",
            "Statement": [
              {
                "Sid": "Readers",
                "Effect": "Allow",
                "Principal": {
                  "AWS": [
                    "arn:aws:iam::111122223333:role/bookings-api",
                    "arn:aws:iam::111122223333:role/break-glass"
                  ]
                },
                "Action": "s3:GetObject",
                "Resource": "arn:aws:s3:::acme-exports/*"
              },
              {
                "Sid": "OnlyThroughOurEndpoint",
                "Effect": "Deny",
                "Principal": "*",
                "Action": "s3:*",
                "Resource": "arn:aws:s3:::acme-exports/*",
                "Condition": {
                  "StringEquals": { "aws:SourceVpce": "vpce-0a1b2c3d" }
                }
              }
            ]
          }
      requests:
        - what: The application reads an export through your endpoint
          must: allow
          principal: arn:aws:iam::111122223333:role/bookings-api
          action: s3:GetObject
          resource: arn:aws:s3:::acme-exports/2026/12/clinic-17.csv
          context: {"aws:SourceVpce": vpce-0a1b2c3d}
        - what: The emergency role reads an export from outside the network
          must: allow
          principal: arn:aws:iam::111122223333:role/break-glass
          action: s3:GetObject
          resource: arn:aws:s3:::acme-exports/2026/12/clinic-17.csv
        - what: Somebody uses the application's stolen credentials from their own machine
          must: deny
          principal: arn:aws:iam::111122223333:role/bookings-api
          action: s3:GetObject
          resource: arn:aws:s3:::acme-exports/2026/12/clinic-17.csv
        - what: Somebody uses them through an endpoint in another network
          must: deny
          principal: arn:aws:iam::111122223333:role/bookings-api
          action: s3:GetObject
          resource: arn:aws:s3:::acme-exports/2026/12/clinic-17.csv
          context: {"aws:SourceVpce": vpce-0f9e8d7c}
      solution: |
        {
          "Version": "2012-10-17",
          "Statement": [
            {
              "Sid": "Readers",
              "Effect": "Allow",
              "Principal": {
                "AWS": [
                  "arn:aws:iam::111122223333:role/bookings-api",
                  "arn:aws:iam::111122223333:role/break-glass"
                ]
              },
              "Action": "s3:GetObject",
              "Resource": "arn:aws:s3:::acme-exports/*"
            },
            {
              "Sid": "OnlyThroughOurEndpoint",
              "Effect": "Deny",
              "Principal": "*",
              "Action": "s3:*",
              "Resource": "arn:aws:s3:::acme-exports/*",
              "Condition": {
                "StringNotEquals": { "aws:SourceVpce": "vpce-0a1b2c3d" },
                "ArnNotEquals": { "aws:PrincipalArn": "arn:aws:iam::111122223333:role/break-glass" }
              }
            }
          ]
        }
---
## The problem

AWS services have public addresses. When a server in a private subnet reads from S3, the request normally leaves through a NAT gateway towards S3's public endpoint. The traffic is encrypted and it works, but it means every server needs a way out to the internet, and that way out leads everywhere.

A **VPC endpoint** gives a private path to one service.

## Two kinds

| | Gateway endpoint | Interface endpoint |
|---|---|---|
| Works for | S3 and DynamoDB | Most AWS services, partner services and your own |
| What it is | A target in the route table | A network interface with a private address in your subnet |
| Firewall | None of its own | Has a security group |
| Cost | No extra charge | Per hour and per gigabyte |

Interface endpoints use a technology called **PrivateLink**. Your applications need no change, because with private DNS turned on the service's usual name resolves to the private address.

S3 and DynamoDB offer both kinds. The gateway is the default choice inside one VPC. The interface kind helps when the traffic starts elsewhere, for example in your office over a private link.

## Three gains

1. **No internet path needed.** A subnet that only talks to AWS services can have no route out at all.
2. **The door has rules.** The endpoint has its own policy.
3. **The data can check the door.** A bucket can refuse anything that did not come through your endpoint.

The second and third are where most of the security lives, and both are off until you set them.

## Endpoint policies

A new endpoint gets a policy that allows everything. That includes **other people's buckets**.

Think about what that allows. An attacker controls a server in your sealed-off subnet. They bring credentials for their own AWS account and copy your data to their own bucket, through your endpoint. Your IAM policies have no say, because the attacker is not using your identities.

Narrow it down:

```json
{
  "Effect": "Allow",
  "Principal": "*",
  "Action": "s3:*",
  "Resource": "*",
  "Condition": {
    "StringEquals": {
      "aws:PrincipalOrgID": "o-exampleorgid",
      "aws:ResourceOrgID": "o-exampleorgid"
    }
  }
}
```

Now only your organization's identities can use the door, and only to reach your organization's resources. Expect a few exceptions, such as public buckets that package repositories live in.

An endpoint policy takes nothing from the other policies and adds nothing to them. The caller still needs permission in the usual way.

## Tying data to your network

Temporary credentials work from anywhere. If they leak, the thief can use them at home. A condition changes that:

```json
{
  "Effect": "Deny",
  "Principal": "*",
  "Action": "s3:*",
  "Resource": ["arn:aws:s3:::example-reports", "arn:aws:s3:::example-reports/*"],
  "Condition": {
    "StringNotEquals": { "aws:SourceVpce": "vpce-0a1b2c3d" }
  }
}
```

Read it as "refuse everything that did not come through this endpoint". Written as a **deny**, it holds even if some other policy allows the request.

Notice what happens when the key is missing. A request from the internet has no `aws:SourceVpce`. `StringNotEquals` counts a missing key as "not equal", so the deny applies, which is what you want here.

## What it breaks

That policy also refuses:

- people using the console from their browser,
- AWS services that act for you, such as one that writes logs or runs queries,
- other accounts and networks you forgot,
- **you**, when you try to fix the policy from your laptop.

So go in this order:

1. Look in CloudTrail for who uses the bucket and from where. You need data events for reads and writes of objects.
2. Add exceptions. `aws:PrincipalIsAWSService` covers AWS services that call directly. `aws:ViaAWSService` covers services that call on behalf of one of your identities. Name an emergency role.
3. Try it on one bucket that matters little.
4. Enforce, and watch for `AccessDenied`.

## The data perimeter

Put the pieces together and you get a **data perimeter**: only trusted identities reach trusted resources from expected networks.

| Question | Where it is enforced | Typical condition |
|---|---|---|
| Is this one of our identities? | Resource policies and endpoint policies | `aws:PrincipalOrgID` |
| Is this one of our resources? | Service control policies and endpoint policies | `aws:ResourceOrgID` |
| Is this one of our networks? | Service control policies and resource policies | `aws:SourceVpc`, `aws:SourceVpce`, `aws:SourceIp` |

Each catches something different. The first keeps strangers out of your data. The second stops your own identities from copying data to a stranger's account. The third makes stolen credentials fail outside your walls.

A perimeter is a coarse outer fence. It does not say which of your own roles should read which bucket. Least privilege still has to.
