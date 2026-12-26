---
title: KMS and envelope encryption
level: intermediate
needs: [data.s3-security]
summary: |
  AWS KMS holds keys that never leave the service in plaintext. Services encrypt data with a
  data key and KMS encrypts that data key with your KMS key, which is envelope encryption.
  Every decrypt is an API call that is authorized and logged. With a customer managed key the
  key policy becomes a second, independent access control on the data. Encryption at rest
  protects against some threats and not others, so it matters to know which.
sheets: [Cryptographic_Storage_Cheat_Sheet.md, Key_Management_Cheat_Sheet.md]
resources:
  - {title: "AWS KMS concepts", url: "https://docs.aws.amazon.com/kms/latest/developerguide/concepts.html", type: doc, source: AWS}
  - {title: "Key policies in AWS KMS", url: "https://docs.aws.amazon.com/kms/latest/developerguide/key-policies.html", type: doc, source: AWS}
  - {title: "AWS KMS cryptographic details", url: "https://docs.aws.amazon.com/kms/latest/cryptographic-details/intro.html", type: paper, source: AWS}
opener: >-
  Two buckets are encrypted at rest. One uses the key S3 manages for you, the other a key you created yourself
  in KMS. Both are made public by mistake. Do you expect the same outcome?
ideas:
  - id: key-for-a-key
    title: Why there are two keys
    idea: >-
      A data key encrypts the file. The KMS key encrypts that data key and never leaves KMS. Only the small data
      key travels, so large files stay fast and every use of the main key can be checked.
  - id: second-lock
    title: What your own key adds
    idea: >-
      A second permission. Reading the file then needs access to the object and to the key, given in different
      places, so one mistake is not enough. An anonymous visitor can never use the key.
  - id: what-it-does-not-stop
    title: Who encryption at rest does not stop
    idea: >-
      Anyone allowed both the data and the key. A hijacked application decrypts exactly as it always did.
  - id: key-policy-first
    title: Who has the last word on a key
    idea: >-
      The key policy. IAM policies count only if the key policy says so. The usual opening statement hands the
      decision to the account's IAM policies, so check whether you wanted that.
  - id: admin-is-not-user
    title: Splitting the people who hold keys
    idea: >-
      Those who manage a key should not be able to decrypt with it, and those who decrypt should not be able to
      change its policy or delete it.
  - id: losing-the-key
    title: What rotation and deletion really do
    idea: >-
      Rotation gives new data a new key and keeps the old ones, so nothing is encrypted again. Deleting a key
      makes its data unreadable for good, so disable it first and wait.
checks:
  - q: What is envelope encryption?
    a: Data is encrypted with a data key, and the data key is encrypted with a key held in KMS. The encrypted data key is stored next to the data.
  - q: What is the difference between an AWS managed key and a customer managed key?
    a: >-
      An AWS managed key is created and controlled by AWS for a service in your account, and you cannot
      edit its policy. A customer managed key is yours to control, including its key policy, rotation and deletion.
boss:
  questions:
    - ideas: [key-for-a-key]
      q: Explain envelope encryption and why KMS uses it instead of encrypting your data directly.
      rubric:
        - A data key encrypts the data and the KMS key encrypts the data key
        - The KMS key never leaves KMS, and only small data keys are sent to it
        - Large data is encrypted locally, which is fast and avoids sending data to KMS
        - Access to the data requires permission to decrypt the data key, which is authorized and logged
      followups:
        - What does key rotation change under envelope encryption, and what does it not change?
    - ideas: [second-lock, what-it-does-not-stop]
      q: What threats does encryption at rest with KMS protect against, and what does it not?
      rubric:
        - It protects against physical media theft and access to the storage layer outside the service
        - With a customer managed key it adds an authorization layer, so storage access alone is not enough
        - It does not protect against a principal that has both data and decrypt permissions, such as a compromised application role
        - It supports compliance and auditability through logged key use
      followups:
        - A bucket is made public by mistake. Does SSE-KMS help, and why?
    - ideas: [key-policy-first, admin-is-not-user]
      q: How does a KMS key policy differ from other resource policies, and why does that matter?
      rubric:
        - The key policy is the primary authority, and IAM policies only work if the key policy enables them
        - The common default statement delegates to the account, which lets IAM policies grant access
        - Key administrators and key users should be separated
        - Cross-account use needs both the key policy and the other account's IAM policy
      followups:
        - What happens to the data if a key is scheduled for deletion and deleted?
    - ideas: [losing-the-key, what-it-does-not-stop]
      q: >-
        An application role that could decrypt customer files was compromised last week. A colleague proposes rotating the
        KMS key as the fix. What does that achieve?
      rubric:
        - Rotation makes new material for future encryption and keeps the old material, so old files decrypt as before
        - It changes nobody's permissions, so the compromised role could still decrypt everything
        - The real fixes are stopping the stolen sessions, closing the hole, and narrowing what the role may do
        - Files that were already read are gone, and no change to the key brings them back
      followups:
        - When would you encrypt the data again under a new key?
    - ideas: [admin-is-not-user, losing-the-key, key-policy-first]
      q: >-
        An attacker gets the credentials of a key administrator who has never been allowed to decrypt anything. What can the
        attacker do, and which controls limit it?
      rubric:
        - An administrator who can change the key policy can give themselves permission to decrypt
        - They can disable the key or schedule its deletion, which holds the data hostage
        - Deletion has a waiting period of at least 7 days, so an alert on it leaves time to cancel
        - Limit it by keeping policy changes and deletion to very few roles, denying them elsewhere with an SCP, and requiring approval
      followups:
        - Which CloudTrail events would you alert on?
    - move: repair
      ideas: [key-policy-first, admin-is-not-user]
      q: >-
        This key protects clinic exports. The role exports-api must decrypt, and the role key-admin must manage the key
        without being able to decrypt. The key should no longer leave decisions to the account's IAM policies. Fix the key policy.
      policy: resource
      exhibit:
        title: Key policy for the exports key
        language: json
        text: |
          {
            "Version": "2012-10-17",
            "Statement": [
              {
                "Sid": "AccountDecides",
                "Effect": "Allow",
                "Principal": { "AWS": "arn:aws:iam::111122223333:root" },
                "Action": "kms:*",
                "Resource": "*"
              },
              {
                "Sid": "Admin",
                "Effect": "Allow",
                "Principal": { "AWS": "arn:aws:iam::111122223333:role/key-admin" },
                "Action": "kms:*",
                "Resource": "*"
              }
            ]
          }
      requests:
        - what: The exports service decrypts an export
          must: allow
          principal: arn:aws:iam::111122223333:role/exports-api
          action: kms:Decrypt
          resource: arn:aws:kms:eu-west-1:111122223333:key/1a2b3c4d-5e6f-4a1b-8c2d-9e0f1a2b3c4d
        - what: The key administrator changes the key policy
          must: allow
          principal: arn:aws:iam::111122223333:role/key-admin
          action: kms:PutKeyPolicy
          resource: arn:aws:kms:eu-west-1:111122223333:key/1a2b3c4d-5e6f-4a1b-8c2d-9e0f1a2b3c4d
        - what: The key administrator disables the key
          must: allow
          principal: arn:aws:iam::111122223333:role/key-admin
          action: kms:DisableKey
          resource: arn:aws:kms:eu-west-1:111122223333:key/1a2b3c4d-5e6f-4a1b-8c2d-9e0f1a2b3c4d
        - what: The key administrator decrypts an export
          must: deny
          principal: arn:aws:iam::111122223333:role/key-admin
          action: kms:Decrypt
          resource: arn:aws:kms:eu-west-1:111122223333:key/1a2b3c4d-5e6f-4a1b-8c2d-9e0f1a2b3c4d
        - what: Another role in the account, with a broad IAM policy, decrypts an export
          must: deny
          principal: arn:aws:iam::111122223333:role/reporting
          action: kms:Decrypt
          resource: arn:aws:kms:eu-west-1:111122223333:key/1a2b3c4d-5e6f-4a1b-8c2d-9e0f1a2b3c4d
        - what: The exports service schedules the key for deletion
          must: deny
          principal: arn:aws:iam::111122223333:role/exports-api
          action: kms:ScheduleKeyDeletion
          resource: arn:aws:kms:eu-west-1:111122223333:key/1a2b3c4d-5e6f-4a1b-8c2d-9e0f1a2b3c4d
      solution: |
        {
          "Version": "2012-10-17",
          "Statement": [
            {
              "Sid": "ExportsDecrypt",
              "Effect": "Allow",
              "Principal": { "AWS": "arn:aws:iam::111122223333:role/exports-api" },
              "Action": "kms:Decrypt",
              "Resource": "*"
            },
            {
              "Sid": "Admin",
              "Effect": "Allow",
              "Principal": { "AWS": "arn:aws:iam::111122223333:role/key-admin" },
              "Action": [
                "kms:Describe*",
                "kms:Get*",
                "kms:List*",
                "kms:PutKeyPolicy",
                "kms:EnableKey",
                "kms:DisableKey",
                "kms:ScheduleKeyDeletion",
                "kms:CancelKeyDeletion"
              ],
              "Resource": "*"
            }
          ]
        }
---
## What KMS is

AWS Key Management Service (KMS) keeps encryption keys and uses them for you. A KMS key cannot be exported in readable form. You send KMS a request, it checks whether you may use the key, does the work, and records it in CloudTrail.

That makes a key more than mathematics. It is a **permission that is checked and logged every time**.

## Envelope encryption

KMS accepts only small pieces of data. For everything else, services use two keys.

```
write:  ask KMS for a data key  →  get it twice, readable and encrypted
        encrypt the file with the readable one, then throw that one away
        store the encrypted data key next to the file

read:   send the encrypted data key to KMS  →  KMS checks permission
        get the readable data key back  →  decrypt the file
```

It is called an envelope because one key is wrapped in another. The big file never travels to KMS, and nobody can read it without a visit to KMS.

## Who owns the key

| | AWS owned | AWS managed | Customer managed |
|---|---|---|---|
| Example | S3's default encryption | `aws/s3` | One you create |
| You can see it | No | Yes | Yes |
| You can change its policy | No | No | Yes |
| Can be used from another account | Not relevant | No | Yes, if you allow it |

Choose a customer managed key when you want the key to be a control: a separate permission, separate logging, or the power to switch it off.

## What it protects against

| Threat | Does a customer managed key help? |
|---|---|
| A disk is stolen from a data center | Yes, as any encryption at rest does |
| The bucket is made public | Yes, because anonymous requests cannot use the key |
| A role can read the bucket and has no right to the key | Yes |
| The application that may use the key is hijacked | No |
| Someone with administrator rights in the account | Only if the key policy does not let them in |

The fourth row matters most. "It is encrypted at rest" says nothing about an attacker who arrives through the front door with the application's own permissions.

## The key policy comes first

With most resources, an IAM policy is enough within one account. KMS is stricter. **Unless the key policy allows it, IAM policies have no effect on the key.**

Keys usually start with this statement:

```json
{
  "Effect": "Allow",
  "Principal": { "AWS": "arn:aws:iam::111122223333:root" },
  "Action": "kms:*",
  "Resource": "*"
}
```

It looks as if it gives the root user everything. In fact it says that this account's IAM policies may decide. That is convenient, and it means that anyone with a broad IAM policy, such as `kms:Decrypt` on `*`, can use the key.

For your most sensitive data, leave that out and name the roles. Take care, though. If the only named administrator is deleted, nobody can manage the key, and you will need AWS Support.

In a key policy, `"Resource": "*"` means this key and no other.

**From another account**, both sides must agree: your key policy, and an IAM policy in the other account.

## Managing and using are different jobs

- **Administrators** set the policy, enable, disable, and schedule deletion. They have no need to decrypt.
- **Users** encrypt and decrypt. They have no need to change anything.

Be honest about the limit. Someone who may change the policy can add themselves as a user. The split still helps, because that step is a rare and loud event that you can alert on.

**Grants** are a third way in. AWS services create them to use a key for a while on your behalf. Remember to look at them when you list who can use a key.

## Two useful conditions

- **Encryption context** is a label, such as a clinic's ID, given when encrypting and required again when decrypting. It is not secret. It appears in CloudTrail, and a policy can insist on a certain value.
- **`kms:ViaService`** allows use of the key only through a named service, such as S3. The role can then read objects, and cannot call KMS directly.

## Rotation

Automatic rotation gives the key new material, once a year unless you choose otherwise. The old material is kept so that old data still decrypts.

Rotation does **not** encrypt your data again, and it does not lock anyone out. It limits how much is encrypted under one piece of material. After a break-in, change permissions. Rotating the key does not help.

## Deletion

Delete a key and everything encrypted under it is unreadable, for you as well. So KMS makes you wait between 7 and 30 days, and you can cancel during that time.

- To stop using a key, **disable** it. That can be undone.
- Alert on `ScheduleKeyDeletion` and `DisableKey`. Either may be a mistake or an attack, and you want to know within minutes.
- Allow deletion to almost nobody.

## In a review

1. For each sensitive store, whose key is it, and does that matter here?
2. Does the key policy hand decisions to IAM? If so, who has `kms:Decrypt` on `*`?
3. Can the people who manage a key also use it?
4. Who hears about it when a key is scheduled for deletion?
