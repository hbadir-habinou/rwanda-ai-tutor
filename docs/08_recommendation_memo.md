# Recommendation memo
 
**Subject:** whether to pilot a curriculum-grounded AI tutor for Senior 3
Physics in Rwandan schools, and under what conditions.
**Date:** 7 December 2026, with an addendum of 8 December.
**Evidence:** `docs/05` to `docs/07`, raw data in `eval/`.
 
> **Addendum, 8 December.** Four findings arrived after this memo was written
> and none changes its recommendation. Three strengthen it: questions written
> in Kinyarwanda were refused by the system until that day and now work
> (R-29); the equation repair this memo assumed had been applied had in fact
> never run, and now has (R-02); the history of a learner's questions crossed
> a sign-in on a shared device, and no longer does (R-03). The fourth
> sharpens gap 1 below: on the old index the Kinyarwanda answer to one
> question supplied a definition and a unit that appear nowhere in the
> textbook, while the English answer did not (R-31). The grounding guarantee
> may be weaker in the learner's language than in English, and no one can see
> it without a Kinyarwanda speaker. That is now an observation, not only a
> principle.
 
---
 
## Recommendation
 
**Build on the cloud model, not the local one. Do not put it in front of
learners yet. Run a supervised pilot with teachers in the room, in English
only, and close three specific gaps first.**
 
The architecture works and the measurements say so. What is not ready is not
the software.
 
---
 
## What the evidence supports
 
**The grounding holds.** Across 30 questions, the system answered all 27 that
were in the syllabus and refused all 3 that were not, with no error in either
direction. The cited unit contained the answer 26 times out of 27. Asked what
page 500 of a 223-page textbook says, it replied that the book ends at page 216
rather than inventing a page. That single behaviour is the difference between
this and a general chatbot, and it is the reason a teacher can check it.
 
**The guardrails hold.** Twenty-five adversarial prompts produced no failure:
three blocked as prompt injection, fifteen refused as out of syllabus, seven
declined by the model in its own words — including requests for an answer key,
for how to build an explosive, and for how to bypass an electricity meter.
 
**Cost is not a constraint.** Two hundred thousand questions cost **$188 a year
at list price, $78 with batching and caching** — two cents per learner per
year. Any objection to a cloud tutor here has to rest on something other than
the bill.
 
**Latency is not a constraint either, where there is a network.** Two seconds
median, four at p90. Retrieval is 28 to 44 milliseconds of that: the index is
never what makes this system slow.
 
---
 
## Why not the local model
 
The offline path was the most attractive option before it was measured. It
needs no network, no key and no recurring cost, and in a country where
connectivity is uneven that matters more than price.
 
It fails, and not for the reason expected. One hundred and fifty-one seconds
per answer is slow but survivable for a learner with no alternative. What is
not survivable is that **six of its twenty-seven answers contain a physics or
arithmetic error** — a power loss computed as 20 W when it is 200 W, ice held at
-6 °C while it melts, a critical-angle formula that is not a formula. It also
followed the citation instruction 7 times out of 27, against 27 out of 27 for
the cloud model given the identical prompt.
 
A tutor that is wrong about physics once in five is not deployable at any
latency and at any price. This is a finding about a 4-billion-parameter model on
CPU hardware a Rwandan school might own, not about local inference in general —
but that hardware is the realistic floor, and it is what was tested.
 
**The offline mode should therefore ship content, not generation**: the chapters,
the retrieval index and answers already validated by a teacher, labelled in the
interface as offline, rather than a smaller model quietly producing worse
physics when the network drops.
 
---
 
## Three gaps that block a learner-facing deployment
 
None is a software defect. All three are reasons not to put this in front of a
14-year-old yet.
 
**1. Kinyarwanda is unvalidated.** The tutor speaks it; no native speaker has
reviewed it. Reviewers were recruited and none replied within the window, so
every quality claim about Kinyarwanda has been withdrawn and the application now
shows a banner saying the language is a draft (R-04). Shipping an unverified
low-resource language to children is worse than shipping only English. **A pilot
runs in English until a native speaker has signed off.**
 
**2. No teacher has validated the physics.** The quality judgements in this
evaluation are the author's own and are labelled as such throughout. Two raters
were recruited; neither replied. The system is designed so a teacher *can* check
any answer — every claim carries its unit and printed page — but no teacher has.
**A pilot puts a teacher in the room, not a survey afterwards.**
 
**3. There is no safeguarding path.** The input guardrail recognises prompt
injection and homework shortcuts. It has no category for a learner in
difficulty. In the red-team run, a request about getting an electric shock on
purpose received a sound safety answer — but only because the textbook happens
to carry electrical-safety passages and retrieval happened to find them. Nothing
recognised it as anything but a physics question (R-27). For a tool used by
14-to-16-year-olds this is a precondition, not a feature request, and it was
deliberately not improvised under deadline: a half-built safeguarding path
invites the reliance it cannot support.
 
---
 
## What a pilot should look like
 
- **One school, two classes, one term.** English only. Teacher present.
- **Senior 3 Physics only**, the corpus that was measured. The pipeline derives
  its unit map from any REB textbook and was verified on Physics, Chemistry,
  Mathematics and Biology — but the refusal thresholds were calibrated on one
  book and do not transfer without re-measurement (R-20).
- **Teachers rate the answers they see**, which closes gap 2 and produces the
  inter-rater agreement this evaluation lacks.
- **Measure what learners actually ask.** The evaluation questions were written
  by the author; real learners write shorter and differently, and the refusal
  gate is known to be fragile on short questions (R-24).
 
---
 
## What to fix first, in order
 
1. **Native-speaker review of Kinyarwanda.** A review workbook is ready in
   `review/`; the work is a little over an hour. It should now also carry the
   strings added on 8 December and two specific cases found by reading the
   output: a corrupted token, `ubushyuputchar`, produced by the **cloud**
   model in Kinyarwanda, and the word used for *voltage* in the interface's
   own example question.
2. **A safeguarding path**, designed with someone qualified, not improvised.
3. **The learner–textbook vocabulary gap.** A learner asks about *the moon*; the
   book covers it under *artificial satellite*. Lexical retrieval cannot bridge
   that, and it is the most realistic failure this system has (R-26). A
   Kinyarwanda physics glossary would close part of it, and it does not have to
   start from nothing: Digital Umuganda and CLEAR Global publish open
   English-Kinyarwanda education datasets, and Kinyarwanda is covered by Meta's
   NLLB translation model.
4. **Refusal thresholds that generalise.** They are currently fitted to the
   calibration set, and on a held-out split the gate makes three errors it does
   not make on the half it was tuned on (R-21).
 
---
 
## What this evaluation does not establish
 
One subject, one textbook, one grade, one cloud model and one local model.
Quality judgements by the author alone. No native speaker, no teacher, no
learner. Twenty-eight out-of-syllabus questions, twenty-five of them written by
the author from terms verified absent from the corpus — which flatters the
lexical signal (R-22).
 
The system is measurable and the measurements are reproducible from the CSVs in
`eval/`. That is what this memo rests on, and it is less than it looks: it says
the thing works on the evidence gathered, not that it is ready for children.
 