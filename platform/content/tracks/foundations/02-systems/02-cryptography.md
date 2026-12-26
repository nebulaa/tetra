---
title: Hashing, encryption and signatures
level: beginner
needs: [systems.networking]
summary: |
  Three tools do different jobs and are often confused. A hash is a fingerprint that cannot be
  reversed. Encryption hides data from anyone without the key. A signature shows who produced
  data and that it has not changed. Encoding, such as Base64, protects nothing. Most failures
  come from picking the wrong tool, writing your own, or losing control of the key.
sheets: [Password_Storage_Cheat_Sheet.md, Cryptographic_Storage_Cheat_Sheet.md, Key_Management_Cheat_Sheet.md]
resources:
  - {title: "Secure Hash Standard (FIPS 180-4)", url: "https://csrc.nist.gov/pubs/fips/180-4/upd1/final", type: doc, source: NIST}
  - {title: "TLS 1.3 (RFC 8446)", url: "https://www.rfc-editor.org/rfc/rfc8446", type: paper, source: IETF}
  - {title: "OverTheWire Krypton, a cryptography wargame", url: "https://overthewire.org/wargames/krypton/", type: lab, source: OverTheWire}
opener: >-
  A developer says user passwords are safe because they are stored as Base64. What would you tell them?
ideas:
  - id: encoding
    title: A change of spelling
    idea: >-
      Encoding such as Base64 changes how data is written so it can be carried. Anyone can reverse it without a
      key, so it gives no secrecy.
  - id: hashing
    title: A fingerprint
    idea: >-
      A hash gives a fixed-length fingerprint that cannot be run backwards. Passwords need a slow, salted hash made
      for them, such as Argon2id, so guessing is expensive.
  - id: encryption
    title: Hidden until you hold the key
    idea: >-
      Symmetric encryption uses one shared key. Asymmetric encryption uses a public key to encrypt and a private
      key to decrypt. The protection is only as good as the control of the key.
  - id: signatures
    title: Who made this, and is it unchanged
    idea: >-
      A signature is made with a private key and checked with the public one. It shows origin and integrity and
      hides nothing.
  - id: use-the-standard
    title: Do not invent it
    idea: >-
      Use current, reviewed algorithms through well-known libraries, and keep keys out of code. Homemade schemes
      tend to fail in ways their authors cannot see.
checks:
  - q: Can a hash be decrypted?
    a: No. It has no key and no way back. Attackers guess inputs and compare the results.
  - q: Why salt a password hash?
    a: So equal passwords give different hashes and precomputed tables stop working.
  - q: Which key signs and which verifies?
    a: The private key signs and the public key verifies.
boss:
  questions:
    - ideas: [hashing]
      q: >-
        A user table stores passwords as unsalted SHA-256. The table leaks. What can the attacker do, and what
        should have been stored?
      rubric:
        - SHA-256 is fast, so the attacker can try enormous numbers of guesses
        - Without a salt, equal passwords share a hash and precomputed tables work
        - Use a slow salted password hash such as Argon2id, scrypt or bcrypt
      followups:
        - What do you do about the accounts now?
    - ideas: [encoding, encryption, use-the-standard]
      q: >-
        A team keeps customers' ID numbers in a database and says they are protected because they are Base64
        encoded. What is wrong, and what would protect them?
      rubric:
        - Base64 is encoding and anyone can reverse it
        - Encrypt the field with a standard authenticated algorithm from a known library
        - Keep the key apart from the data, for example in a key management service
      followups:
        - The application can decrypt the field. What does encryption still protect against?
    - ideas: [signatures]
      q: >-
        Your service accepts webhooks that say a payment was made. How do you know a message really came from the
        payment provider and was not changed?
      rubric:
        - Verify a signature or message authentication code over the body
        - Reject the message if it does not verify
        - Guard against replay, for example with a timestamp or a unique id
      followups:
        - The message arrives over TLS. Why check it as well?
---
## Four things that look alike

| | Reversible? | Needs a key? | Use it for |
|---|---|---|---|
| Encoding (Base64) | Yes, by anyone | No | Carrying bytes through text |
| Hashing (SHA-256) | No | No | Fingerprints and integrity checks |
| Encryption (AES-GCM) | Yes, with the key | Yes | Keeping data secret |
| Signature (Ed25519) | Not applicable | Yes | Proving origin and integrity |

```
echo -n 'hunter2' | base64          # aHVudGVyMg==
echo -n 'aHVudGVyMg==' | base64 -d  # hunter2
```

## Passwords are a special case

A general hash is designed to be fast, which helps someone guessing passwords. Password hashing functions such as **Argon2id** are slow on purpose and take a **salt**, a random value stored with each hash.

## Keys

Encryption moves the problem to the key. A key committed to git, baked into an image or stored beside the data protects very little. Keep keys in a key or secrets manager, limit who may use them and be able to replace them.

## Rules that save trouble

Do not design your own algorithm or protocol. Use a maintained library with safe defaults, and prefer modes that detect tampering.
