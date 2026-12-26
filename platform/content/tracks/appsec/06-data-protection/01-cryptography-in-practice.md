---
title: Cryptography in practice
level: intermediate
needs: [authentication.passwords-and-mfa]
summary: |
  You rarely need to understand the mathematics, and you do need to choose the right tool. Hash to compare, encrypt to hide, sign to prove. Use a
  well-known library at its highest level, authenticated encryption with a fresh nonce each time, and random numbers made for secrets. The hard part
  is the key: where it lives, who can use it and how it is changed.
sheets: [Cryptographic_Storage_Cheat_Sheet.md, Key_Management_Cheat_Sheet.md, Transport_Layer_Security_Cheat_Sheet.md, Post_Quantum_Cryptography_Cheat_Sheet.md]
resources:
  - {title: "Cryptopals crypto challenges", url: "https://cryptopals.com/", type: lab, source: Cryptopals}
  - {title: "A04:2025 Cryptographic Failures", url: "https://owasp.org/Top10/2025/A04_2025-Cryptographic_Failures/", type: doc, source: OWASP}
  - {title: "Python cryptography, Fernet", url: "https://cryptography.io/en/latest/fernet/", type: doc, source: PyCA}
opener: >-
  You store people's passport numbers. A colleague says "Just encrypt them, then we are safe". What would you ask before you agree?
ideas:
  - id: right-tool
    title: Four tools for four jobs
    idea: >-
      A hash compares without revealing. Encryption hides and can be undone with the key. A signature proves who wrote something. A
      password hash is slow on purpose. Encoding, such as Base64, protects nothing.
  - id: do-not-build
    title: Whose code to use
    idea: >-
      A well-known library, at the level that makes the choices for you. Mistakes in cryptography do not show. The result looks just as
      scrambled as the right one.
  - id: hide-and-protect
    title: What good encryption also does
    idea: >-
      It notices changes. Authenticated encryption, such as AES-GCM, refuses data that somebody altered. Without that, an attacker can change
      a message they cannot read.
  - id: fresh-every-time
    title: What must never repeat
    idea: >-
      The nonce, for the same key. Reusing one with GCM reveals data and breaks the protection against changes. Take random values from a
      source made for secrets.
  - id: key-is-the-problem
    title: Where the difficulty went
    idea: >-
      Into the key. If it lies next to the data, encryption changes nothing. Keep it in a key service, decide who may use it, and be able to
      change it.
  - id: who-is-locked-out
    title: What encryption protects from
    idea: >-
      Only from people who get the data without the key. Someone who uses your application normally, or breaks into it, gets the data
      decrypted.
checks:
  - q: Is Base64 a way to protect data?
    a: No. It is only another way of writing. Anybody can turn it back without a key.
  - q: What is envelope encryption?
    a: Data is encrypted with a data key, and that key is encrypted with a second key kept in a key service. The data key can be stored next to the data.
boss:
  questions:
    - ideas: [right-tool]
      q: >-
        For each of these, choose hash, password hash, encryption or signature, and say why: a user's password, a card number needed for monthly payments,
        a downloaded update, a check for whether two files are equal.
      rubric:
        - The password gets a slow password hash, because it never needs to be read again
        - The card number gets encryption, because it has to be read again, or better, is left with the payment provider
        - The update gets a signature, because the receiver must know who made it
        - The two files are compared by an ordinary cryptographic hash
      followups:
        - Why does a plain hash of a phone number not hide it?
    - ideas: [who-is-locked-out, key-is-the-problem]
      q: >-
        A team encrypts a database column. The key is in the application's settings on the same server. What have they gained, against whom, and what
        would gain more?
      rubric:
        - Someone who gets only a copy of the database or a backup cannot read the column
        - Someone who breaks into the application or the server gets the key as well
        - A key service keeps the key out of reach, records each use, and can be switched off
        - Not storing the data at all, or shortening it, often gains the most
      followups:
        - How do you search for a value in an encrypted column?
    - ideas: [hide-and-protect, fresh-every-time]
      q: >-
        Explain to a colleague what a nonce is and what happens if AES-GCM uses the same one twice with the same key. How do you make sure it does not
        happen?
      rubric:
        - It is a value used once for each message, and it is not secret
        - Two messages with the same nonce and key reveal how their contents relate, and let an attacker forge messages
        - Use a library that makes the nonce itself, or random ones with limits on how much one key encrypts
        - A counter that restarts after a crash is a typical cause
      followups:
        - Where do you store the nonce?
    - ideas: [key-is-the-problem, do-not-build]
      q: >-
        The encryption key is ten years old, and a former employee may have a copy. Plan the change for a table with 200 million rows, without closing the
        shop.
      rubric:
        - Store with each row which key was used, so that two keys can work at the same time
        - Encrypt new and changed rows with the new key at once, and the rest in the background
        - With envelope encryption, only the small data keys have to be encrypted again, unless they leaked themselves
        - Switch the old key off only when nothing uses it, and remember the backups
      followups:
        - The former employee may also have old data. What does the new key change about that?
    - move: spot
      ideas: [fresh-every-time, hide-and-protect, right-tool, key-is-the-problem]
      q: >-
        This helper encrypts patients' notes. Mark the lines that weaken it.
      exhibit:
        title: lib/notes_crypto.py
        language: python
        text: |
          import base64, os
          from cryptography.hazmat.primitives.ciphers.aead import AESGCM

          KEY = base64.b64decode(os.environ.get("NOTES_KEY") or "YWNtZS1kZXYta2V5LTEyMzQ1Njc4OTAxMjM0NTY3ODk=")
          NONCE = b"acmeletter01"

          def seal(patient_id, text):
              box = AESGCM(KEY)
              data = box.encrypt(NONCE, text.encode(), str(patient_id).encode())
              return base64.b64encode(data).decode()

          def unseal(patient_id, stored):
              box = AESGCM(KEY)
              return box.decrypt(NONCE, base64.b64decode(stored), str(patient_id).encode()).decode()

          def public_reference(patient_id):
              return base64.b64encode(f"patient-{patient_id}".encode()).decode()
      problems:
        - find: 'KEY = base64.b64decode(os.environ.get("NOTES_KEY") or "YWNtZS1kZXYta2V5LTEyMzQ1Njc4OTAxMjM0NTY3ODk=")'
          why: >-
            If the setting is missing, the application quietly uses a key that everyone with the code knows. Fail at startup, and keep the key in a
            key service.
        - find: 'NONCE = b"acmeletter01"'
          why: >-
            Every note uses the same nonce with the same key. That breaks GCM. Make a new random one for each note and store it with the note.
        - find: 'return base64.b64encode(f"patient-{patient_id}".encode()).decode()'
          why: >-
            Base64 hides nothing, so a "public" reference contains the patient's ID for all to read. Use a random reference and store it.
    - ideas: [do-not-build, right-tool, hide-and-protect]
      q: >-
        A vendor says that their product uses "military-grade 256-bit proprietary encryption". What do you make of it, and what do you ask?
      rubric:
        - The size of the key says little, and mistakes are nearly always in how it is used
        - Proprietary is a warning, since trusted methods are public and have been attacked for years
        - Asks which algorithm and library, where keys are kept, who can use them and how they are changed
        - Asks what the encryption is meant to protect against
      followups:
        - Which answer would make you end the conversation?
---

## Choose the tool

Most mistakes begin with the wrong tool.

| You want to | Use | Example |
|---|---|---|
| Hide something and read it again later | **Encryption** | AES-GCM |
| Compare without storing the original | **Hash** | SHA-256 |
| Check a password | **Password hash**, slow on purpose | Argon2id |
| Prove who wrote it and that nothing changed | **Signature** | Ed25519 |
| Prove the same between two parties sharing a secret | **MAC** | HMAC-SHA-256 |
| Send it safely over the network | **TLS** | HTTPS |

**Base64** is on none of these rows. It is a way of writing, like capital letters.

A hash hides only what cannot be guessed. There are not many phone numbers, so someone can hash them all and compare. To hide values from a small set, use a MAC with a secret key.

## Do not build it

Broken encryption looks exactly like good encryption. Tests pass, data looks scrambled, and nothing fails until somebody reads it. So:

- Take a well-known library, at its **highest** level. In Python, `Fernet` picks algorithm, nonce and checks for you. Google's Tink and libsodium do so in other languages.
- Be careful with anything called *hazmat* or *low level*.
- Never invent a method, and do not combine parts in a new way.

## If you must choose

**Encryption.** AES-256-GCM or ChaCha20-Poly1305. Both are **authenticated**, which means they also notice changes. Without that, an attacker may not be able to read a message and may still change an amount in it.

Avoid **ECB** mode. Equal blocks look equal, so patterns shine through.

**The nonce.** A value used **once** for each message under the same key. It is not secret, and is stored with the message. If GCM sees the same nonce twice, both messages are in danger, and so is the protection against forgery. Fixed nonces in the code are a common find.

**Random numbers.** Keys, nonces and tokens come from the source made for secrets: `secrets` in Python, `crypto.randomBytes` in Node. `random` and `Math.random()` can be predicted.

**In transit.** TLS 1.2 or 1.3 with normal certificates, everywhere, also inside. Never turn off certificate checks "for now". Search for `verify=False`.

## The key

Encryption takes a big secret and turns it into a small one. The small one is the **key**, and all your care goes there.

- **Where?** Not next to the data, and not in the code. A key service such as KMS uses the key without giving it out.
- **Who?** Decide who may decrypt, and record each use.
- **Changing it?** Note with each value which key was used. Then old and new can work side by side.

With **envelope encryption**, each file has its own data key, and a master key in the key service encrypts those. You can change the master key without touching the files.

## Against whom?

Always ask. Disk encryption protects a **stolen disk**. It does nothing against someone who uses the application, since the system decrypts for them kindly.

| Layer | Protects from |
|---|---|
| Disk or storage | Stolen hardware, careless disposal |
| TLS | Listening on the network |
| Encryption in the application, key elsewhere | A stolen copy of the database, a curious database administrator |
| Encryption on the user's device | You |

Each step down protects more and costs more. In the last one you can no longer search, sort or recover anything. The strongest protection is not to have the data.

## Quantum computers

A large quantum computer would break the public-key methods in use today, RSA and elliptic curves. AES-256 and SHA-256 would hold. Nobody has such a computer now. But traffic recorded today can be read later, which matters if it has to stay secret for decades. New versions of TLS combine an old and a new method (`X25519MLKEM768`), and many browsers and servers use that already. For most teams the task is simple: keep libraries up to date, and know where you use which method, so that you can change it.

## In a review

1. What is each piece of encryption meant to protect from?
2. Where are the keys, and who can use them?
3. Where do nonces come from?
4. Search for `ECB`, `MD5`, `verify=False` and `random`.
5. What happens if we need to change a key tomorrow?
