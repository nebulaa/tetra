---
title: NIST AI RMF and MITRE ATLAS
level: advanced
needs: [foundations.owasp-llm-top-10]
summary: |
  Frameworks give structure and a shared language. The NIST AI Risk Management Framework
  organises the work into four functions, which are govern, map, measure and manage. MITRE
  ATLAS catalogues how adversaries attack AI systems, in the style of ATT&CK, with real case
  studies. The OWASP lists name the common weaknesses. Used together they answer who is
  accountable, what could happen, how you would know, and what you are doing about it.
resources:
  - {title: "AI Risk Management Framework", url: "https://www.nist.gov/itl/ai-risk-management-framework", type: doc, source: NIST}
  - {title: "MITRE ATLAS", url: "https://atlas.mitre.org/", type: doc, source: MITRE}
  - {title: "European Union, the AI Act", url: "https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai", type: doc, source: European Commission}
  - {title: "Secure AI Framework", url: "https://saif.google/", type: doc, source: Google}
  - {title: "OWASP Top 10 for LLM Applications", url: "https://genai.owasp.org/top-10-for-llm-applications-2026/", type: doc, source: OWASP}
opener: >-
  You want to know if a house is safe. You could use a checklist, a book about burglars, or the building
  regulations. What would you learn from each, and what from none of them?
ideas:
  - id: three-kinds-of-help
    title: What the frameworks are for
    idea: >-
      NIST's framework organizes the work, ATLAS shows what attackers do, and OWASP's lists name the common
      weaknesses. They answer different questions.
  - id: govern-map
    title: Who and what
    idea: >-
      Govern: who is responsible, and who may say no. Map: what the system is for, with which data, and whom it
      affects.
  - id: measure-manage
    title: How bad and what now
    idea: >-
      Measure: tests and numbers instead of opinions. Manage: decide what to do, do it, and look again.
  - id: atlas-is-the-attacker
    title: When to use ATLAS
    idea: >-
      For threat modeling and for alarms. You go through the steps of an attacker and ask whether you would
      notice them.
  - id: paper-is-not-proof
    title: What being compliant says
    idea: >-
      That a practice exists. Whether it holds is shown only by a test against your own system.
  - id: law-is-different
    title: What the law adds
    idea: >-
      Frameworks are voluntary, laws are not. They go by the use. The same model can be free in one use and
      strictly regulated in another.
checks:
  - q: What are the four functions of the NIST AI RMF?
    a: Govern, map, measure and manage.
  - q: How does MITRE ATLAS relate to MITRE ATT&CK?
    a: It uses the same structure of tactics and techniques, focused on attacks against AI and machine learning systems, with case studies.
boss:
  questions:
    - ideas: [govern-map, measure-manage]
      q: Describe the four functions of the NIST AI RMF and what each looks like in practice for an LLM product.
      rubric:
        - Govern covers accountability, policy and culture, such as naming an owner and an approval process
        - Map covers understanding context and risks, such as documenting the use case, data and who is affected
        - Measure covers assessing and tracking risks, such as evaluations, red teaming and metrics
        - Manage covers prioritising and acting on risks, such as mitigations, monitoring and incident response
      followups:
        - Which function do engineering teams most often skip?
    - ideas: [atlas-is-the-attacker]
      q: How would you use MITRE ATLAS in a threat modeling session?
      rubric:
        - As a catalogue of adversary tactics and techniques relevant to AI systems
        - To check the model for techniques not yet considered, such as poisoning, extraction or injection
        - To learn from its case studies of real attacks
        - To map detections and mitigations to techniques for coverage analysis
      followups:
        - What does ATLAS give you that the OWASP Top 10 does not?
    - ideas: [paper-is-not-proof]
      q: A framework says you are compliant. Does that mean the system is secure?
      rubric:
        - No, compliance shows defined practices exist, not that they are effective against real attacks
        - Frameworks are general and cannot capture a specific system's architecture and risks
        - Security needs evidence from testing, such as evaluations and red teaming
        - Frameworks remain valuable for completeness, accountability and communication
      followups:
        - How do you stop a framework exercise becoming paperwork?
    - ideas: [law-is-different, govern-map]
      q: >-
        A team wants to use a model that sorts applications for jobs. "It is the same model we use for appointment reminders, and that was approved." What do you say?
      rubric:
        - The use counts and not only the model, and here it is about people's chances
        - Such uses can be strictly regulated, for example as high risk in the European Union
        - Looks again at who is affected, which mistakes would harm whom, and who decides in the end
        - Brings in legal and HR, and plans tests for unequal treatment
        - Offers a smaller step, for example help with writing job advertisements
      followups:
        - A person always makes the final decision. Does this settle it?
    - ideas: [three-kinds-of-help, paper-is-not-proof]
      q: >-
        A small company with 30 people wants to "do AI governance properly" and has printed out four frameworks. They have half a day a week for it. What do you recommend?
      rubric:
        - Begins with a list of what is in use, with owner, purpose and data
        - Picks out the one or two uses that could do the most harm
        - Uses one framework as a structure and leaves out what does not apply
        - Tests the most dangerous use for real instead of filling in tables
        - Writes one page of rules that people understand
      followups:
        - What would you add only after a year?
    - move: spot
      ideas: [measure-manage, paper-is-not-proof, govern-map]
      q: >-
        This is an entry in the register of AI risks. Mark what looks like governance and would not help anybody.
      exhibit:
        title: Register, entry 7, support assistant
        language: yaml
        text: |
          system: support assistant
          purpose: answers questions about bookings, no decisions
          data: bookings and messages of signed-in patients
          affected: patients, support team
          owner: "the AI working group"
          risks:
            - what: instructions hidden in patients' messages
              harm: reads or changes other patients' bookings
              measured_by: "the vendor says that the model is safe"
              treatment: tools limited to the signed-in patient
            - what: wrong information about refunds
              harm: patients lose money, company is liable
              measured_by: 50 questions each week, checked by support
              treatment: "will be monitored"
          remaining_risk: accepted by the head of support on 3 November
          next_look: when needed
      problems:
        - find: 'owner: "the AI working group"'
          why: >-
            A group is nobody. One person has to be able to say yes and no, and be called at night.
        - find: 'measured_by: "the vendor says that the model is safe"'
          why: >-
            The vendor does not know your tools and data. It has to be tested on your own system.
        - find: 'treatment: "will be monitored"'
          why: >-
            Watching changes nothing. It needs an action, for example a fixed text for refunds or a limit at which it is switched off.
        - find: 'next_look: when needed'
          why: >-
            Nobody will ever need it. Set a date, and events that trigger a new look, such as a new model or a new tool.
---
## Three books about the same house

You want to know whether a house is safe.

- The book on **building a house** tells you who is responsible for what, and in which order.
- The book on **burglars** shows how they get in.
- The list of **frequent defects** says that cellar windows are often left open.

None of them has seen **your** house.

| | Kind | Helps with |
|---|---|---|
| **NIST AI RMF** | Organizing | Who decides, what do we do, in which order? |
| **MITRE ATLAS** | Burglars | What do attackers do, and would we notice? |
| **OWASP lists** | Defects | What goes wrong most often? |

## Four functions

NIST's framework from 2023 divides the work into four parts. Here they are for a support assistant:

- **Govern.** *Who?* One person is the owner. It is written down who may switch it off.
- **Map.** *What?* It answers questions about bookings. It sees the bookings of signed-in patients. It must not decide about refunds.
- **Measure.** *How bad?* Fifty answers are checked each week. An attack through a message was tried out.
- **Manage.** *What now?* The tool is limited to the patient's own bookings. The remaining risk is accepted by name, with a date.

Teams like to skip **Map**. Then they measure something, and nobody knows whether it is the right thing.

The framework is being renewed. In December 2026, NIST published a **draft of version 2.0**, which speaks of "super intelligence" instead of AI. It is open for comments until February 2027. Until it is final, version 1.0 is the one to work with. Look at NIST's page for the current state.

## The book on burglars

ATLAS is built like ATT&CK. Its columns are the **goals** of an attacker, from first looking around to doing harm, with **techniques** below them and real cases.

Use it when you draw a system. Take one technique after another and ask three questions. Is this possible here? What would stop it? **Would we notice?** The last one gives you a list of missing alarms.

## The law

Frameworks are voluntary. Laws are not, and they go by the **use**.

In the European Union, the **AI Act** applies in stages. Some uses are forbidden, for others there are strict duties, for example where work, education or credit are concerned, and for many there are few. Most of it has applied since August 2026. The dates for high-risk uses were put off to December 2027 and August 2028.

So the question "is this model allowed?" is the wrong one. "Is this model allowed **for this**?" is better. And this page is no legal advice. Ask somebody who gives it.

## Compliant is not safe

A full table proves that somebody has filled in a table. "Measured by: vendor's statement" fulfils the form.

You recognize good entries because somebody could **do something different** after reading them. They contain a name, a number, a date and a test.

## In a review

1. Do we know all the systems, and does each have one owner?
2. For each use, whom could it harm?
3. Which number tells us that it is getting worse?
4. Which steps of an attacker would we not notice?
5. When did a framework last make us change something?
