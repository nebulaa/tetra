---
title: S3 security
level: beginner
needs: [iam.policy-evaluation]
summary: |
  S3 buckets are private by default. Exposure comes from bucket policies or ACLs that grant
  access too widely. Block Public Access, set at the account level, overrides those mistakes.
  Access is controlled by IAM policies and bucket policies together, ACLs should stay disabled,
  and sharing a single object is done with a short-lived pre-signed URL. Versioning and Object
  Lock protect against deletion and ransomware, and data events record who read what.
resources:
  - {title: "Security best practices for Amazon S3", url: "https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html", type: doc, source: AWS}
  - {title: "Blocking public access to your S3 storage", url: "https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html", type: doc, source: AWS}
  - {title: "flaws.cloud", url: "http://flaws.cloud/", type: lab, source: Scott Piper}
  - {title: "Sharing objects with presigned URLs", url: "https://docs.aws.amazon.com/AmazonS3/latest/userguide/ShareObjectPreSignedURL.html", type: doc, source: AWS}
opener: >-
  New S3 buckets are private and encrypted the moment you create them. Yet companies still leak files from S3.
  How do you think that happens?
ideas:
  - id: someone-opened-it
    title: How a private bucket becomes public
    idea: >-
      Somebody grants access too widely: a policy that names everyone, an old access list, or a signed-in
      stranger counted as trusted. The bucket did what it was told.
  - id: block-public-access
    title: The switch that overrules mistakes
    idea: >-
      Block Public Access refuses public policies and access lists whatever a bucket says. Turn it on for the
      whole account or organization, and stop anyone turning it off.
  - id: encryption-is-not-access
    title: What default encryption does not do
    idea: >-
      S3 encrypts every object and decrypts it for anyone allowed to read it. If the bucket is public, the
      public gets readable files.
  - id: signed-links
    title: Sharing one file for a short time
    idea: >-
      A pre-signed URL carries the signer's permission for one object until it expires. Whoever holds the link
      can use it, so check who is asking before you make one, and keep it short.
  - id: survive-deletion
    title: Getting files back after an attack
    idea: >-
      Versioning keeps old copies. Object Lock stops anyone removing them for a set time. A copy in another
      account survives even if this account's administrators are compromised.
  - id: who-read-what
    title: Knowing who read which file
    idea: >-
      Reads of objects are data events in CloudTrail, which are off until you turn them on and cost extra.
      Without them you cannot say what a thief took.
checks:
  - q: What does account-level Block Public Access do?
    a: It prevents any bucket in the account from being made public through a policy or ACL, whatever an individual bucket's settings say.
  - q: Who is a pre-signed URL's request authorized as?
    a: The principal that signed it. The URL works only while that principal still has permission and until the URL expires.
boss:
  questions:
    - ideas: [someone-opened-it, block-public-access]
      q: How do S3 buckets end up public, and what would you put in place so it cannot happen?
      rubric:
        - Through a bucket policy with a wildcard principal or through public ACLs
        - Enable Block Public Access at the account level, which overrides bucket-level policies and ACLs
        - Prevent it being turned off with an SCP, and keep ACLs disabled with bucket owner enforced
        - Detect exceptions with IAM Access Analyzer or Config rules
      followups:
        - A team genuinely needs to serve public files. What do you give them instead of a public bucket?
    - ideas: [signed-links]
      q: How does a pre-signed URL work, and what are its risks?
      rubric:
        - It is a URL signed with a principal's credentials that grants a specific action on a specific object for a limited time
        - Anyone holding the URL can use it until it expires
        - Risks include leaks through logs, referrers or chat, so expiry should be short
        - The application must check that the requesting user is entitled to the object before generating it
      followups:
        - How long can a pre-signed URL made with role credentials actually remain valid?
    - ideas: [survive-deletion]
      q: How would you protect critical data in S3 against deletion or ransomware by someone with stolen credentials?
      rubric:
        - Versioning, so overwrites and deletes can be reversed
        - Object Lock or MFA delete, so versions cannot be removed during a retention period
        - Replication or backups to a separate account with different access
        - Least privilege on delete and lifecycle permissions, with monitoring of bulk deletes
      followups:
        - Why does replication to the same account under the same roles not fully solve this?
    - ideas: [encryption-is-not-access, someone-opened-it]
      q: >-
        A bucket with customer files was public for a month. A manager says not to worry, because S3 encrypts everything by
        default. Is the manager right?
      rubric:
        - No, because S3 decrypts the object for every request that is allowed, and the public was allowed
        - Default encryption protects against someone reaching the storage underneath, such as a stolen disk
        - With a customer managed KMS key it would have been different, because anonymous requests cannot use the key
        - Treat it as a leak, and find out what was read and by whom
      followups:
        - What would you need to have turned on to answer who read what?
    - ideas: [who-read-what, survive-deletion]
      q: >-
        On Monday morning thousands of files are missing from a bucket, and a note asks for money. The bucket has versioning
        and nothing else. Walk me through what you check and what you can still do.
      rubric:
        - With versioning a normal delete only adds a marker, so the older versions may still be there to restore
        - An attacker who was allowed to delete versions, or to add a rule that expires them, may have removed those as well
        - Find and cut off the credentials that were used before restoring anything
        - Without data events in CloudTrail you may not learn which files were read or copied, so say that openly
      followups:
        - Which single setting would have made this attack fail?
    - move: repair
      ideas: [someone-opened-it, block-public-access]
      q: >-
        The clinic portal reads documents from this bucket, and one import job adds new ones. Someone made the policy work by
        letting everybody in. Fix it so that each role can do its own job and nobody else can do anything.
      policy: resource
      exhibit:
        title: Bucket policy for acme-documents
        language: json
        text: |
          {
            "Version": "2012-10-17",
            "Statement": [
              {
                "Sid": "PortalReads",
                "Effect": "Allow",
                "Principal": "*",
                "Action": "s3:GetObject",
                "Resource": "arn:aws:s3:::acme-documents/*"
              },
              {
                "Sid": "ImportWrites",
                "Effect": "Allow",
                "Principal": { "AWS": "arn:aws:iam::111122223333:root" },
                "Action": "s3:*",
                "Resource": "arn:aws:s3:::acme-documents/*"
              }
            ]
          }
      requests:
        - what: The portal reads a document
          must: allow
          principal: arn:aws:iam::111122223333:role/portal
          action: s3:GetObject
          resource: arn:aws:s3:::acme-documents/clinic-17/letter.pdf
        - what: The import job adds a document
          must: allow
          principal: arn:aws:iam::111122223333:role/document-import
          action: s3:PutObject
          resource: arn:aws:s3:::acme-documents/clinic-17/letter.pdf
        - what: A stranger's account reads a document
          must: deny
          principal: arn:aws:iam::777788889999:user/stranger
          action: s3:GetObject
          resource: arn:aws:s3:::acme-documents/clinic-17/letter.pdf
        - what: The import job deletes a document
          must: deny
          principal: arn:aws:iam::111122223333:role/document-import
          action: s3:DeleteObject
          resource: arn:aws:s3:::acme-documents/clinic-17/letter.pdf
        - what: The portal replaces a document
          must: deny
          principal: arn:aws:iam::111122223333:role/portal
          action: s3:PutObject
          resource: arn:aws:s3:::acme-documents/clinic-17/letter.pdf
      solution: |
        {
          "Version": "2012-10-17",
          "Statement": [
            {
              "Sid": "PortalReads",
              "Effect": "Allow",
              "Principal": { "AWS": "arn:aws:iam::111122223333:role/portal" },
              "Action": "s3:GetObject",
              "Resource": "arn:aws:s3:::acme-documents/*"
            },
            {
              "Sid": "ImportWrites",
              "Effect": "Allow",
              "Principal": { "AWS": "arn:aws:iam::111122223333:role/document-import" },
              "Action": "s3:PutObject",
              "Resource": "arn:aws:s3:::acme-documents/*"
            }
          ]
        }
---
## Private until somebody changes it

A new bucket is private. Its access lists are switched off, public access is blocked, and every object is encrypted. A leak is almost always a decision somebody made, usually to get something working.

The usual ways:

- A bucket policy with `"Principal": "*"` and no condition that narrows it.
- An old bucket that still uses access lists (ACLs) open to everyone, or to any signed-in AWS user, which means anyone with an AWS account.
- A link or a credential that ended up somewhere public.
- An application that hands out files without checking who asked.

The last one is common and no bucket setting will catch it.

## Who decides

Two kinds of policy grant access to a bucket.

| Policy | Attached to | Good for |
|---|---|---|
| Identity policy | A role | "This application may read these buckets" |
| Bucket policy | The bucket | Other accounts, and rules that hold for everyone, such as "only over TLS" |

Within one account, an allow in either is enough. A deny in either wins.

Mind the two kinds of resource. Listing is an action on the bucket, `arn:aws:s3:::example-reports`. Reading, writing and deleting are actions on objects, `arn:aws:s3:::example-reports/*`. A policy that names the wrong one either does nothing or does not protect what you think.

Leave **ACLs** off. They are an older system, hard to audit, and new buckets do not use them.

## Block Public Access

Block Public Access sits above policies and access lists. When it is on, S3 refuses new public policies and ignores existing public grants.

You can set it on a bucket, on an account, or for the whole organization. When the levels differ, the strictest one counts. So:

1. Turn it on for the organization or for every account.
2. Deny the action that changes it with a service control policy.
3. If something really must be public, serve it through CloudFront from a private bucket.

It stops *public* access. It does not stop a policy that names one wrong account, so review those too. **IAM Access Analyzer** lists every bucket that somebody outside can reach.

## Encryption is not access control

S3 encrypts every new object. When a request is allowed, S3 decrypts the object and hands it over. The reader never notices.

So default encryption helps if someone reaches the storage underneath. It does nothing about a public bucket. The public is allowed, and gets readable files.

A **customer managed KMS key** changes this. The reader must then be allowed to use the key as well, and an anonymous visitor can never be. The next topic explains it.

## Sharing one object

A **pre-signed URL** lets someone without AWS credentials do one thing, such as download one object. Your application signs it.

- It has the permissions of whoever signed it, and stops working if they lose those permissions.
- It lasts up to seven days when signed with long-term keys. Signed with a role's temporary credentials, it stops when those expire, even if the link says longer.
- **Anyone who has the link can use it.** Links get into logs, chats and browser histories.

So keep it to minutes, and check that the person asking may have *this* file before you sign. That check is yours to write. S3 only sees a valid signature.

## Surviving deletion

Assume that one day someone with real credentials will try to delete or encrypt everything.

| Control | What it does | Limit |
|---|---|---|
| Versioning | Deleting adds a marker, and overwriting keeps the old copy | Someone allowed to delete versions can still remove them |
| Object Lock | Versions cannot be deleted until a date you set | In governance mode, people with a special permission can override it. In compliance mode nobody can, the root user included |
| Copy in another account | Survives if this whole account is lost | Useless if the same people control both accounts |

Watch **lifecycle rules** too. An attacker who may edit them can ask S3 to expire every version, and S3 will do the deleting for them.

Compliance mode really means nobody. Try it with a short period first, because you will pay to store whatever you lock.

## Knowing what was read

By default CloudTrail records changes to the bucket itself and not reads or writes of objects. Those are **data events**. You turn them on, and you pay for them.

Turn them on for buckets that hold anything you would have to report losing. After a leak, the first question is which files were taken. Without data events the honest answer is "assume all of them".

## In a review

1. Is Block Public Access on above the bucket level, and who can turn it off?
2. What does Access Analyzer list, and is each entry expected?
3. Who can delete versions or edit lifecycle rules?
4. Where does the application check that a user may have a file?
5. If this bucket leaked today, could you say who read what?
