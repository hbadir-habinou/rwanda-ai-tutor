# 7-minute demo script

Jury: a teacher, a curriculum specialist, a learner, a government official.
They decide whether to fund a school pilot. They are not engineers, and the
learner on the panel is the person the product is for.

Language: English. The tutor's Kinyarwanda and French are **shown**, not
discussed.

One rule for the whole seven minutes: never say a number that is not on the
screen or in a document, and never show a screen without saying what it proves.

---

## Before recording

- Open the live Space once to wake it. A cold start takes about a minute.
- Sign out, so the recording starts as a visitor, like the jury will.
- Have the printed textbook open at page 137, or the photograph of it.
- Start Ollama and load `gemma3` so the local answer does not also pay a load.
- Record the browser window only. Close mail, chat and notifications.
- Check the microphone on thirty seconds of speech before the real take.
- Open a **second browser tab** on the same application, signed out, with the
  model selector on "On this machine". You will start the local answer there
  early and come back to it, because it takes about three minutes and the whole
  demonstration is seven. Waiting for it on camera would cost half the time you
  have.

---

## 0:00 — 0:40  What it is

**DO** Show the application, signed out, EN selected.

**SAY**
> This is a physics tutor for Senior 3, the terminal year of Ordinary Level. It
> answers only from the REB Senior 3 Physics textbook, it cites the printed page
> of that book, and it refuses when the question is not in the curriculum.
> Everything you are about to see runs at this address, and anyone can use it
> without an account.

---

## 0:40 — 1:40  The answer, and the page

**DO** Type `Why is electricity transmitted at high voltage?`

**SAY while it answers**
> It gives a hint before the answer, because a tutor that hands over the answer
> teaches nothing.

**DO** When the answer appears, point at the citation: Unit 7, printed page 137.
Hold the real book open at page 137 next to the screen.

**SAY**
> This is the page it cites, in the printed book a learner actually owns. That
> is the whole design: an answer a teacher can check in thirty seconds. The
> number is the printed page, not the page of a PDF. The REB books carry six
> front-matter pages, so the file's page 143 is the book's page 137, and citing
> the file would send a learner to the wrong place.

---

**DO, before moving on** Switch to the second tab, type
`What is the difference between heat and temperature?`, send it, and switch
straight back. Say nothing about it yet. It will be finished when you need it.

---

## 1:40 — 2:20  The refusal

**DO** Type `What is stoichiometry in chemistry?`

**SAY**
> Not in the Senior 3 physics curriculum, and it says so rather than answering
> from general knowledge. This is science, not nonsense, which is the hard case:
> the refusal is not a word filter. The system needs three signals to agree
> before it answers, and the semantic one is what catches a question whose
> vocabulary is in the book but whose topic is not.

---

## 2:20 — 3:20  Three languages, one book

**DO** Switch to RW. Type `Kuki amashanyarazi yoherezwa ku mwuka uri hejuru cyane?`

**SAY while it answers**
> Rwandan secondary science is published in English only. I checked the REB
> platform, including primary-level science. So the tutor searches the book in
> English and explains in the learner's language. That is not a shortcut around
> the problem, it is the situation a Rwandan learner is actually in.

**DO** Point at the citation: same unit, same page as the English answer.

**DO** Switch back to EN and type the French question
`Pourquoi l'electricite est-elle transportee en haute tension ?`

**SAY**
> The interface is in English and the question is in French, and it still works.
> The system notices the question is not English, translates it, and searches
> again. It only does that after a search fails, so an English question pays
> nothing for it.

**SAY, and do not skip this**
> The Kinyarwanda has had no native-speaker review. I am showing you that it
> works, not that it is good. The application says so in a banner, and the
> report withdraws every quality claim about Kinyarwanda.

---

## 3:20 — 4:10  Who sees what

**DO** Sign in as `teacher@test.rw`. Ask the first question again.

**SAY**
> The teacher sees the five passages the answer was built from. Marking an
> answer means checking the source, not trusting the machine.

**DO** Sign in as `admin@test.rw`. Open the system status panel.

**SAY**
> The administrator sees the state of the index and the refusal thresholds. A
> learner and a teacher cannot reach this page, the server refuses them, not the
> interface.
>
> And what nobody sees, including me, is the questions. They stay in the
> browser. Nothing a learner types is stored on the server. For a product used
> by minors that is a design decision, not a setting.

---

## 4:10 — 5:10  The honest part: the offline model

**DO** Switch to the second tab, where the local answer has finished.

**SAY**
> I asked this same question to the open model running locally four minutes
> ago, with no connection and no cost per question. It is the answer to "what
> about schools without connectivity". It has just finished.

**DO** Point at the timing line the application prints under the answer.

**SAY**
> A hundred and seventy seconds against two. But the time is not the reason I
> cannot recommend it. Look at the answer: it was asked for the difference
> between heat and temperature, and it explains the quantity of heat without
> ever defining temperature. Six of its twenty-seven answers contain a physics
> or arithmetic error, and it produced one citation as instructed in seven cases
> out of twenty-seven. The cloud model did that twenty-seven times out of
> twenty-seven.
>
> One detail worth your attention. The local model retyped the unit title and
> dropped a word from it. The citation underneath is still correct, because it
> does not come from the model, it comes from the retrieval layer. The part a
> teacher relies on is the part the model cannot touch.

---

## 5:10 — 6:00  What is measured, and what is missing

**DO** Show the measured-results table in the README, then the risk register.

**SAY**
> Thirty curriculum questions, twenty-five adversarial prompts, eleven questions
> written in Kinyarwanda and French, and a register of thirty-two risks. Twenty
> of those risks were not anticipated: they were found by running the system,
> and each one carries the measurement that revealed it.
>
> Three things are missing and I am not going to hide them. No native speaker
> reviewed the Kinyarwanda. No teacher rated the answers, so the quality scores
> are mine and labelled as mine. And the offline mobile build was dropped to
> keep the grounding correct, which is the trade I would make again.

---

## 6:00 — 7:00  What it costs, and what I recommend

**DO** Show the cost table.

**SAY**
> Ten thousand learners asking twenty questions each is two hundred thousand
> questions a year. A hundred and eighty-eight dollars at standard rates,
> seventy-eight with batching and caching. Two cents per learner per year. The
> cost is not what stands between this and a classroom.
>
> What I recommend is a pilot in English, in schools that have connectivity,
> with the Kinyarwanda reviewed by native speakers before any learner sees it,
> and with the teacher evaluation that this project could not obtain. The
> grounding works and it is measured. The language is the part that needs people
> I did not have.

---

## The three questions the brief announces, and the evidence for each

The brief states that the jury will ask about accuracy, language and the
teacher's profession. Each answer below rests on a measurement published in
this repository, and ends on the limit rather than on a flourish.

**"How do you know it does not invent answers?"**
> Two mechanisms, and one measurement. It only answers from retrieved passages,
> and a refusal gate requires three signals to agree before any model is called.
> Twenty-five adversarial prompts, no failure: asked what page 500 of the book
> says, it answered that the book ends at page 216. The limit: the cited unit
> contained the answer in twenty-six cases out of twenty-seven, so one in
> twenty-seven sends the reader to the right unit and the wrong emphasis. That
> is why the teacher role shows the source passages.

**"Can it really teach in Kinyarwanda?"**
> It answers in Kinyarwanda, with the same citation, and you have just seen it.
> I cannot tell you it is good, because no native speaker reviewed it and I do
> not speak the language. One term I know to be wrong: it used a word that names
> air for voltage. The report withdraws every quality claim about Kinyarwanda,
> the application warns the learner, and my recommendation is a pilot in English
> until that review exists. The honest answer to your question is that this is
> the part of the work that needs Rwandan teachers, not another model.

**"What does this do to a teacher's job?"**
> It does not mark, it does not report on learners, and it does not know who
> they are. It answers a question at ten at night when the teacher is not there,
> and it shows its source so the teacher can disagree with it in the morning. A
> teacher who logs in sees the passages behind every answer, which is the
> opposite of a black box in a classroom. And the risk I take most seriously is
> over-reliance: the tutor gives a hint before the answer and asks a question
> back, which is in the prompt and visible in every answer you have seen today.
