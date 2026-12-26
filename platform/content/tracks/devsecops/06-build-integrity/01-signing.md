---
title: Artifact signing
level: intermediate
needs: [secrets-and-identity.oidc-credentials]
summary: |
  A signature shows that a certain identity vouched for exactly this content. It does not show that the content is good. It only protects if somebody checks it, and checks for the right signer. Signing with a short-lived
  identity avoids keys that have to be guarded for years.
sheets: [Software_Supply_Chain_Security_Cheat_Sheet.md, NPM_Security_Cheat_Sheet.md]
resources:
  - {title: "Sigstore overview", url: "https://docs.sigstore.dev/about/overview/", type: doc, source: Sigstore}
  - {title: "Verifying signatures with Cosign", url: "https://docs.sigstore.dev/cosign/verifying/verify/", type: doc, source: Sigstore}
  - {title: "Signing images in Amazon ECR", url: "https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-signing.html", type: doc, source: AWS}
opener: >-
  A parcel arrives with an unbroken seal. What do you know about its contents, and what do you still not know?
ideas:
  - id: exactly-this-by-whom
    title: What a signature shows
    idea: >-
      Two things, that the content has not changed since it was signed, and which identity signed it. Whether the content is any good is a different question.
  - id: unchecked-is-nothing
    title: When it protects
    idea: >-
      Only when somebody checks, and refuses if the check fails. Signing without checking is work without effect.
  - id: expected-signer
    title: What to check
    idea: >-
      Not "is there a valid signature", but "is it from the signer I expect for this product". An attacker can also make valid signatures, with their own identity.
  - id: keys-are-a-burden
    title: The problem with a signing key
    idea: >-
      Whoever has it can sign anything in your name, and it must be guarded for years. If it is lost or stolen, every old signature is in doubt.
  - id: identity-instead
    title: Signing without a lasting key
    idea: >-
      The pipeline proves who it is, gets a certificate for a few minutes, signs, and throws the key away. A public log records that it happened.
  - id: sign-the-digest
    title: What to sign
    idea: >-
      The digest, the fingerprint of the content. A name or a tag can later mean something else.
checks:
  - q: An image has a valid signature. Is it safe to run?
    a: Not necessarily. You know who signed it, and that it is unchanged. If the source or a package was harmful, that was signed as well.
  - q: What is a digest?
    a: A fingerprint calculated from the content, for example with SHA-256. If one byte changes, so does the digest.
boss:
  questions:
    - ideas: [exactly-this-by-whom, unchecked-is-nothing]
      q: >-
        "All our releases are signed, so nobody can slip us a changed one." When is this sentence true, and when is it wrong?
      rubric:
        - True if the deployment checks each release and refuses those that fail
        - Wrong if nobody checks, or if a failed check only leads to a line in a log
        - Wrong if the attacker can use the signing step itself
        - The signature says nothing about whether the content is harmless
      followups:
        - How would you test whether the check really refuses?
    - ideas: [expected-signer]
      q: >-
        A deployment script checks that an image has "a valid signature from the public signing service". An attacker gets a changed image through. How, and what is the right check?
      rubric:
        - Anybody can get a valid signature there with their own identity
        - The check must name the expected identity, such as this repository's release workflow
        - It must also name who confirmed this identity
        - Refuses everything else, even if the signature is valid
      followups:
        - The release workflow gets a new name. What happens, and is that good?
    - ideas: [keys-are-a-burden, identity-instead]
      q: >-
        Your company has signed with one key for eight years. It lies as a secret in the build system. Describe what can go wrong, and how signing with a short-lived identity changes it.
      rubric:
        - Every job that can read the secret can sign anything
        - If it leaks, all signatures since then are in doubt, and all users have to change
        - With an identity there is no key to steal, since it only exists for minutes
        - The danger moves to who may run the release workflow, and that must be protected
        - Use can be seen in a log
      followups:
        - A customer without internet access has to check signatures. What does this mean for your choice?
    - ideas: [sign-the-digest, expected-signer]
      q: >-
        Explain to a colleague why "we signed version 2.4" is not precise enough, and tell them what can happen between signing and starting.
      rubric:
        - A version is a name, and it can be put on another image later
        - The signature belongs to a digest, that is, to exact content
        - If the name is resolved after checking, a different image may start
        - Check and start must use the same digest
      followups:
        - Does a registry that forbids changing tags solve this?
    - move: spot
      ideas: [expected-signer, unchecked-is-nothing, sign-the-digest]
      q: >-
        This script checks an image before it is deployed. Mark why a changed image could still get to production.
      exhibit:
        title: deploy.sh, bookings service
        language: bash
        text: |
          #!/usr/bin/env bash
          set -euo pipefail
          IMAGE="111122223333.dkr.ecr.eu-west-1.amazonaws.com/bookings:$VERSION"
          LOG=/tmp/verify.log

          echo "Checking the signature of $IMAGE"
          cosign verify "$IMAGE" \
            --certificate-identity-regexp '.*' \
            --certificate-oidc-issuer https://token.actions.githubusercontent.com \
            > "$LOG" 2>&1 || echo "Warning: signature check failed, see $LOG"

          aws ecs update-service --cluster production --service bookings \
            --task-definition "$(./render-task.sh "$IMAGE")"
          echo "Deployed $IMAGE"
      problems:
        - find: 'bookings:$VERSION"'
          why: >-
            A tag can be changed between the check and the start. Find out the digest once, and use it for both.
        - find: "--certificate-identity-regexp '.*'"
          why: >-
            This accepts any identity, so any workflow in any repository on GitHub. Name the release workflow of this repository.
        - find: '|| echo "Warning: signature check failed, see $LOG"'
          why: >-
            If the check fails, the script writes a line and deploys anyway. It has to stop here.
    - ideas: [unchecked-is-nothing, keys-are-a-burden, exactly-this-by-whom]
      q: >-
        You have one month to introduce signing in a company with 60 services. What do you do in which order, and why is the signing itself not the hard part?
      rubric:
        - Signs in the shared build template, so that all get it without effort
        - Switches on the check in a mode that only reports, and looks at what would have been refused
        - Finds other ways into production, such as images made by hand or bought ones
        - Then refuses, service by service, with a planned way for emergencies
        - The hard part is that everything unsigned has to be found and dealt with
      followups:
        - What do you do with images from outside, which you did not build?
---

## The seal

A seal on a parcel tells you two things. **Nobody has opened it since**, and **whose seal it is**. It does not tell you what is inside. If the sender packed a snake, it is a snake with a perfect seal.

A digital signature is the same:

| It shows | It does not show |
|---|---|
| The content is unchanged | The content is harmless |
| This identity signed it | This identity was allowed to |
| | That anybody has checked |

## Nobody looks

Many companies sign, and nobody checks. This is easy to explain. Signing is one line in the pipeline. Checking can **stop** something, and then somebody has to act. So it is put off.

An unchecked signature protects against nothing. If you only have time for half, then you have time for none.

**Test it.** Take an unsigned image and try to deploy it. If it starts, you know.

## Whose seal?

The check must not ask "is there a valid signature?" It has to ask "**is it from the one I expect?**"

```bash
cosign verify "$IMAGE_WITH_DIGEST" \
  --certificate-identity "https://github.com/example/shop/.github/workflows/release.yml@refs/heads/main" \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com"
```

- **Identity**: the release workflow of this repository, on the main branch.
- **Issuer**: who vouched for this identity, here GitHub.

An attacker can also make a perfectly valid signature. It then says "signed by the attacker's repository". Only those who compare the name will notice.

## The key

The classic way is a secret signing key. Whoever has it can sign **anything** in your name. So it must be guarded, for years, and used every day. If it is stolen, you can no longer believe any signature made since then, and everyone who checks has to learn a new key.

If you have one, it belongs in a service that signs without giving the key away.

### Without a lasting key

The project **Sigstore** does it differently:

```
pipeline ── "I am release.yml of example/shop" ──▶ Fulcio
         ◀── certificate, valid for minutes ──────
pipeline ── signs the digest, throws the key away
         ── entry ──▶ Rekor, a public log that can only grow
```

- **Fulcio** gives out a short-lived certificate for a proven identity.
- **Rekor** records what was signed, when and by whom. You can look there for signatures in your name that you did not make.
- **Cosign** is the program that you use for this.

There is no key left to steal. The danger moves to a new place, which is **who may run or change the release workflow**. That is what you have to protect now.

The public log is public. For private projects, think about whether names may be seen there, or use another way. Cloud providers can also sign in the registry. Amazon's can do so whenever an image is pushed. Be careful with this one. A signature made on every push also vouches for what an attacker pushes, if they have the registry's password.

## Sign the content, not the name

`shop:2.4` is a label. `shop@sha256:9f2c...` is the content. Sign the digest, check the digest, and **start the same digest**. Otherwise somebody can change the label between checking and starting.

## In a review

1. Who checks the signature, and what happens if it is wrong?
2. Is the expected signer named exactly?
3. Is the thing that was checked also the thing that is started?
4. Is there a lasting key, and who can use it?
5. When did we last try an image with no signature?
