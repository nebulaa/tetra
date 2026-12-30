# Tetra

Language for the open-source security learning app. Implementation details do not belong here.

Version 2 replaced the self-paced checklist model with scored Tests and XP. Terms that only existed in version 1 are listed at the end.

## Language

**Learner**:
The person learning. They can already use a terminal and write some code. A Learner may be new to security or a senior engineer working on advanced topics.
_Avoid_: student, user, candidate, player

**Track**:
One domain of security with a complete path through it, such as Cloud Security or AI Security. A Track is made of Modules and ends with a Final Test. A Track is live or planned.
_Avoid_: course, path, program

**Foundations**:
The short Track every Learner starts with. It teaches the tools and shared vocabulary the other Tracks assume.
_Avoid_: tutorial, onboarding, basics

**Module**:
An ordered slice of a Track covering one area, such as identity and access management. A Module is made of Topics and ends with a Module Test.
_Avoid_: chapter, unit, section

**Topic**:
The smallest unit of curriculum: one idea a Learner can read in a sitting and be questioned on. A Topic has a Summary, a Deep Dive, Resources, Checks and a Topic Test. Also called a sub-module in the product brief.
_Avoid_: lesson, article, page, sub-module (in the interface)

**Idea**:
One of the four to seven things a Learner should understand by the end of a Topic, in teaching order. Its title says what it is about without giving the answer.
_Avoid_: objective, learning goal, rubric point

**Practice**:
An unscored interview on one Topic. The tutor asks, says what was right and wrong, explains, and asks again. There is one per Topic, and it continues where it stopped. The code calls it a spar.
_Avoid_: spar, chat, tutoring session

**Drill**:
A few minutes of small Cards on one Topic, marked one at a time, with some from earlier Topics. A missed Card comes back at the end. It pays a little XP once a day for each Topic and checks nothing off.
_Avoid_: lesson, quiz, game, round

**Card**:
One exercise in a Drill. A Learner picks an answer against a clock, puts steps in order, types a command in a practice terminal that runs nothing, or reads a passage and explains it in their own words.
_Avoid_: question (that word belongs to Tests), flashcard

**Ask**:
A page where the Learner asks the Tutor about Tetra, a Topic or anything they want to learn. It is grounded in what the app does, the list of Tracks and Topics, and the pages the question is about. It never gets check answers or Rubrics, keeps nothing beyond the browser tab and counts for nothing.
_Avoid_: chat tab, assistant

**Mind Map**:
How a Track page shows its Topics: the Track in the middle, a branch for each Module, and each Topic growing from the one it needs. Workshop lessons hang from it as dashed nodes.
_Avoid_: graph, tree

**Workshop**:
Where the Learner asks for a lesson on any cybersecurity or technology topic and a Model writes it. A Workshop lesson has the same parts as a Topic and can be read, practised and tested, but nobody has reviewed it. It hangs in a Track's Mind Map when it fits one, and counts towards nothing on the path.
_Avoid_: custom Topic, generator, sandbox

**Clarity**:
How well the Learner has shown they understand an Idea in Practice. It is unseen, shaky, or clear. An Idea turns clear when the Learner uses it correctly, in their own words, on a later question than the one where it first came up.
_Avoid_: mastery, Score, progress

**Level**:
How demanding a Topic or Module is: beginner, intermediate, advanced or architect. Architect means decisions and trade-offs across a whole organization. Not to be confused with Player Level.
_Avoid_: difficulty (that word belongs to Tests), tier

**Summary**:
The few lines at the top of a Topic that state the idea. Always present.

**Deep Dive**:
The detailed explanation in a Topic: mechanism, examples, code or configuration, and trade-offs. A Topic without one is a Draft.
_Avoid_: lesson, body, article

**Draft**:
A Topic that ships with a Summary, Resources, Checks and a Topic Test, and no Deep Dive yet. It can be read and tested.

**Resource**:
A link to free, reputable material outside the app: documentation, a video, a lab, a paper or a tool.
_Avoid_: reference, ref

**Quick Check**:
Three multiple-choice questions a Topic opens with, to see whether the Learner knows it already. Passing opens the Topic early and nothing more.
_Avoid_: quiz, placement test (in the interface)

**Check**:
A sample question on a Topic with a model answer the Learner reveals. It awards nothing. It is for the Learner to try themselves before a Test.
_Avoid_: quiz, exam

**Test**:
Questions that score what the Learner knows, without hints. There are four kinds: Topic Test, Module Test, Final Test and Capstone. A Review is a short one. The code calls it a fight, and its questions a boss.
_Avoid_: fight, boss, exam, quiz (in the interface)

**Topic Test**:
The Test of a single Topic. Asks up to three questions.

**Module Test**:
The Test at the end of a Module. Asks up to five questions that mix its Topics with scenarios that cross them. It ends when three are failed.

**Final Test**:
The Test at the end of a Track: a longer Interview on realistic scenarios. It opens when every Module Test in the Track is passed.

**Capstone**:
One attack that runs through all four Tracks, from a pull request to an AI assistant. Seven questions in the order of the attack, and every one is asked. It opens when the Final Test of each Track except Foundations is passed. The Timer runs only in Interview Mode.
_Avoid_: final incident, finale

**Exhibit**:
The policy, configuration, workflow, log or code that a question is about, shown with line numbers. At most 40 lines.
_Avoid_: snippet, artifact, sample

**Move**:
What a question asks the Learner to do. In **Spot** they mark the lines of an Exhibit that are the problem. In **Repair** they edit an Exhibit until it is safe and still works. In **Defend** they explain in their own words. A Topic Test asks the hands-on Moves first and Defend last. Every Move except Defend is scored by rules, without a Model.
_Avoid_: question type, exercise, task

**Range**:
A pretend support assistant, run on the Learner's own Model with fake tools and fake data. The Learner attacks it with a support ticket, limits its tools, and attacks again. Optional, and it earns no XP.
_Avoid_: lab, sandbox, simulator

**Rubric**:
The points a strong answer to one question covers. An answer is scored by which Rubric points it hits. After a pass the Learner sees all of it. After a fail they see only the points they hit, because the question may come back.
_Avoid_: answer key, model answer (that is what a Check has)

**Score**:
A number from 0 to 100 for the Learner's answer to one question, including any follow-ups. In a Defend question it follows from the Rubric points covered and any false claims. In a Spot question it follows from the problems found and any lines marked that are fine. In a Repair question it follows from which requests the repaired policy lets through and which it stops. Scores add up to the points needed for a pass.

**Interview**:
The follow-up questions in a Test about what an answer missed or about the trade-offs in it. The score for the question is then judged on the whole exchange. Also called grilling.
_Avoid_: chat, conversation

**Timer**:
The time allowed for each answer in Interview Mode. When it ends, whatever the Learner has written is submitted.

**Interview Mode**:
A Test with the Timer on, which pays more XP. The Learner turns it on in Settings. Final Tests always use it, and other Tests have no Timer without it.
_Avoid_: timed mode, hard mode

**Difficulty**:
Easy, normal or hard. It sets the Score needed to pass a question, how long the Timer runs in Interview Mode, how hard the Interview pushes, and the XP multiplier. The Learner chooses it.
_Avoid_: level

**Checked Off**:
Said of a Topic whose Topic Test, or whose Module Test, the Learner has passed. A Topic's test opens once every Topic it needs is checked off. It can be read and practised at any time.
_Avoid_: completed, unlocked, passed

**Cleared**:
A Topic, Module or Track whose Test the Learner has passed at least once.
_Avoid_: completed, done, passed

**Stars**:
One to three, awarded on a pass by average Score.

**Verdict**:
The conclusion after a Test: understood, shaky or not yet.

**Self-Grading**:
How a Defend question is scored when no Model is connected. The Learner answers, the Rubric is revealed, and the Learner marks the points they covered. It earns half XP.

**XP**:
Points earned from Tests, and a few from Drills. A Test's XP depends on its kind, the average Score and the Difficulty. Taking a Test again pays only the improvement over the Learner's best result.
_Avoid_: points, score

**Player Level**:
A number computed from total XP. It measures how much the Learner has done. Rank measures what they still know.
_Avoid_: Level (alone, which describes Topics)

**Held**:
What a Topic becomes when the Learner passes a Review of it 21 days or more after it was Checked Off. It stays Held.
_Avoid_: mastered, retained, completed

**Rusty**:
A Topic whose Review is overdue. It is a sign on the Track and takes nothing away.

**Rank**:
The Learner's standing in one Track, from how many of its Topics are Held: Recruit (1), Analyst (3), Engineer (8), Architect (16), Sentinel (24). There is none before the first Held Topic. A Rank never drops. Foundations and Workshop lessons have no Rank.
_Avoid_: level, title

**Review**:
The day's questions on Checked Off Topics that came due, one for each, up to five, mixed across Tracks. There is one a day. Each Topic passes or fails by itself: passing pushes its next Review further out, failing brings it back the next day.
_Avoid_: patrol, revision, retake

**Streak**:
The number of weeks in a row in which the Learner answered a question, in Practice, a Drill or a Test, on at least three days.

**Name**:
What the tutor calls the Learner. Optional, and it does not have to be real.
_Avoid_: character, username, profile name

**Tutor**:
The voice on a Topic page, in Practice and in Ask. The Learner can name it; "Oracle" is the default. It answers from the Source of Truth and says so when a question goes past it. In Practice and in Ask it may then answer from general knowledge.
_Avoid_: chatbot, assistant, AI Explanation

**Home Page**:
The first screen. It fits one window: what to do next, and progress through every Track.
_Avoid_: map, dashboard, Learn page

**Source of Truth**:
The material The tutor and the scoring must stay on: a Topic's Summary, Deep Dive and Checks, and the OWASP cheat sheets shipped with the app. If that material does not contain the answer, the AI says so and does not invent one. The exceptions are an answer that goes beyond the page in Practice, and Ask. Web search is never used.
_Avoid_: knowledge base, RAG corpus, prompt

**Model**:
The language model that powers the tutor and scores the Tests. The Learner chooses one Provider and one Model for the whole app, and can name a Fallback Model.

**Fallback Model**:
A second Model that answers when the first hangs or fails. It never answers a message the first one declined.
_Avoid_: backup model (a Backup is a copy of Progress)

**Provider**:
Where the Model runs: a hosted service such as Anthropic, OpenAI or Google, or a Local Model Runtime such as Ollama.

**Local Model Runtime**:
Software on the Learner's machine that runs a Model. Ollama is an example, not the concept.
_Avoid_: Ollama (as the name of the concept)

**Progress**:
Everything the Learner has earned: XP, Tests, Practice, Workshop lessons, what is Cleared, Review schedule, Held Topics, Topics visited, and the names they chose. Progress does not include API keys or settings.
_Avoid_: save file, state

**Archive**:
A file holding Progress and nothing else. Downloading one is an export. Restoring one replaces Progress.
_Avoid_: backup (as the name of the file), dump

**Backup**:
Writing an Archive automatically to a folder on the Learner's machine, and optionally to a storage bucket, after each Test.
