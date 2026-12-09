# Evaluation results
 
Produced by `scripts/run_eval.py`. Raw output, one file per run:
`eval/results_gemini_en.csv` and `eval/results_ollama_v2.csv` for the model
comparison, `eval/results_gemini_vision.csv` for the index comparison,
`eval/written_before.csv`, `eval/written_after.csv` and
`eval/written_after_vision.csv` for the questions written in French and
Kinyarwanda, `eval/adversarial_gemini.csv` for the red team.
 
## Models compared
 
| | Provider | Access | Role |
|---|---|---|---|
| A | Gemini | cloud, free tier | development and benchmark |
| B | Claude | cloud, paid | quality reference |
| C | Open model via Ollama | local | offline / low-connectivity path |
 
## Hardware for the local model
 
The local model was benchmarked on a laptop representative of what a Rwandan
school or a well-equipped learner might actually own, rather than on a
workstation:
 
| | |
|---|---|
| CPU | 4-core, 3.18 GHz |
| RAM | 16 GB |
| GPU | NVIDIA GeForce 940MX, **2 GB VRAM** (2016 entry-level) |
| Inference | CPU only — 2 GB VRAM does not hold a usable model |
 
This constraint is a finding, not an inconvenience: it is the realistic
hardware floor for any offline deployment in schools.
 
## Prompt-following varies sharply between models
 
Same prompt, same retrieved context, same question — *"Why is solar energy good
for Rwanda?"* — run on 2026-12-04:
 
| Model | Total | Retrieval | Model | Protocol followed | Citation |
|---|---|---|---|---|---|
| gemini-3.8-flash | — | — | — | all steps, clean prose | once, p. 41 |
| gemini-2.5-flash (1st attempt) | 5.70 s | 0.043 s | 5.66 s | **stopped after the hint** | once, p. 41 |
| gemini-2.5-flash (hardened prompt) | 1.19 s | 0.044 s | 1.14 s | **skipped step 3**, printed step numbers | once, p. 41 |
| gemini-3.5-flash-lite | 2.12 s | 0.028 s | 2.09 s | all steps, but printed the instruction labels | **repeated 5×** |
 
After the prompt was rewritten to describe the shape of a good answer rather
than a numbered procedure, both weaker models produced clean prose with the
full protocol and a single closing citation.
 
| Model | Run 1 | Run 2 | Retrieval |
|---|---|---|---|
| gemini-2.5-flash | 1.19 s | **12.33 s** | 0.037–0.044 s |
| gemini-3.5-flash-lite | 2.12 s | **4.27 s** | 0.028–0.044 s |
 
**A single measurement is not a latency.** The same model on the same question
varied by a factor of ten between runs. Only a median over the full question
set, with a p90, is reportable; `scripts/run_eval.py` produces both.
 
Three findings matter more than the timings.
 
**Retrieval is never the bottleneck.** It runs in 28–44 milliseconds, against
1.1–5.7 seconds for the model: under 2% of total latency. Any work on
responsiveness belongs on the model side, not the index.
 
**Weaker models leak the prompt scaffolding to the learner.** Asked for a
five-step teaching protocol, `gemini-2.5-flash` and `gemini-3.5-flash-lite`
printed the step names — *"2. Give a HINT:"* — as if filling in a form, which a
14-year-old should never see. The prompt was rewritten to describe the shape of
a good answer rather than a numbered procedure. This is a property of the
prompt-model pair, not of either alone, and it is why the same prompt must be
used unchanged across all three models when the benchmark is finally run.
 
## Results
 
Two runs completed. The English curriculum set on the cloud model is the one
measurement still missing; it is the direct comparison and it is listed as the
first task in `01_workplan.md`.
 
### The two runs
 
Same thirty questions, same index of 395 chunks, same gate, same prompt. Only
the model changes.
 
`python scripts/run_eval.py --providers ollama --out eval/results_ollama_v2.csv`
— 7 December, `gemma3` (3.3 GB, 4B class) on CPU, 69 minutes.
 
`python scripts/run_eval.py --providers gemini --out eval/results_gemini_en.csv --delay 5`
— 7 December, `gemini-3.5-flash-lite`.
 
| | Gemini 3.5 Flash-Lite | gemma3, local CPU |
|---|---|---|
| Answered when it should answer | 27/27 | 27/27 |
| Refused when it should refuse | 3/3 | 3/3 |
| Answered when it should have refused | 0 | 0 |
| Cited unit contains the answer | 26/27 | 26/27 |
| Citation well formed | 27/27 | 25/27 |
| Exactly one citation, as instructed | **27/27** | **7/27** |
| Latency, median | **2 s** | **151 s** |
| Latency, p90 / max | 4 s / 20 s | 222 s / 258 s |
| Answer length, median | 192 tokens | 321 tokens |
 
**The first four rows are identical, and that is the point.** The gate, the
retrieval and the unit attribution do not depend on the model, so they should
not move between runs — and they do not. The single unit mismatch is the same
question in both runs: *How does an optical fibre transmit information?* is
answered from Unit 8, Refraction of Light, rather than Unit 9,
Telecommunication Channels. Optical fibres work by total internal reflection,
so Unit 8 is where the mechanism is explained; the attribution is arguable
rather than wrong. What matters here is that it is identical across models,
which is the evidence that the harness isolates one variable.
 
### Why Flash-Lite rather than Flash
 
Not a preference. The free tier allows roughly 20 requests per day on a Flash
model and about 500 on Flash-Lite; a thirty-question evaluation cannot run on
the former. This is R-17 deciding the experiment rather than merely delaying
it, and it is worth stating plainly: **Flash-Lite is the cloud model a
budget-constrained deployment could actually sustain**, which makes it the
honest comparison for this project rather than a fallback.
 
### The prompt mattered more than the model
 
On 4 December the same `gemini-3.5-flash-lite` printed the instruction labels
and repeated its citation five times, against a prompt written as a numbered
procedure. The prompt was rewritten to describe the shape of a good answer
instead. On 7 December, same model, same questions: **27 answers out of 27
carry exactly one citation at the end, and none prints a step name.**
 
Only the prompt changed between the two runs. The local model, given that same
rewritten prompt, still follows it 7 times out of 27 — so the instruction is
followable and the weaker model is what fails to follow it.
 
### Content defects
 
Mechanical metrics do not measure whether an answer is right. The two models
fail in different ways, and the difference matters more than the counts.
 
**gemma3, local** — six of twenty-seven answers contain a physics or
arithmetic error, listed individually below. Sixteen contain corrupted text
(`let'`-type breakage, a unit title mangled into *Non-Rateable Sources*), three
invent a learner's reply and answer it, and two hit the generation ceiling, one
degenerating into a line of dots.
 
- *Why is electrical power transmitted at high voltage?* — "P = 10² × 2 = 20 W".
  It is 200 W.
- *What is latent heat of fusion?* — "a temperature of -6 degrees Celsius
  (6°C)", then "the ice does not immediately get warmer, it stays at -6°C until
  it melts at 0°C". Ice warms from -6°C to 0°C; the plateau is at 0°C.
- *What is total internal reflection?* — "the formula for the critical angle
  which is 0°/1.5 = 41.5°". That is not a formula.
- *What is the difference between heat and temperature?* — conflates precisely
  the two quantities the question asks to distinguish.
- *Why does a car tend to skid when taking a bend too fast?* — "not strong
  enough to overcome the force of gravity". Gravity is not the relevant force.
- *Name three passive electronic components.* — answers a question that was not
  asked, invents an LED circuit, and lists "resistor, capacitor, resistor".
 
**Gemini 3.5 Flash-Lite** — no factual error found. Two answers are incomplete:
 
- *Describe the three modes of heat transfer.* — names conduction, convection
  and radiation, then explains conduction only.
- *State Archimedes' principle.* — writes that the principle "relates the
  buoyant force to the weight of the fluid displaced", which describes what the
  principle is about without ever stating it. A learner copying this into an
  examination has not answered.
 
The distinction is the finding: one model says things that are false, the other
says things that are true but partial. Both are defects; only the first is
dangerous to a learner who cannot tell.
 
**These readings are the author's own and are marked as such throughout.**
Confirming or overturning them is what the teacher raters were recruited for,
and neither replied (R-04).
 
## Two more comparisons, each with one variable
 
### The index: with and without the vision pass
 
Until 8 December the index being demonstrated had been built with
`--skip-vision` and carried **zero** LaTeX. The mitigation described in R-02
existed in code and had never run: `build_index.py` never loaded `.env`, so
the API key was absent and all 47 transcriptions failed without a message.
Rebuilt with 60 pages transcribed, same thirty questions, same gate, same
prompt, same model:
 
| | Index without vision | Index with vision |
|---|---|---|
| Answered when it should answer | 27/27 | 27/27 |
| Refused when it should refuse | 3/3 | 3/3 |
| Cited unit contains the answer | 26/27 | 26/27 |
| Citation well formed | 27/27 | 26/27 |
| **Formula carried over, when the cited page has one** | **4/10** | **6/10** |
| Formulas in the answers, total | 18 | 24 |
 
**Everything that does not depend on the page text is identical**, and the
gate makes exactly the same 55 calibration decisions on both indexes. That is
the evidence this comparison isolates the equation repair and nothing else.
 
The clearest single case is the refractive index. Before: *"the refractive
index n is given by dividing c by v"*, a sentence. After: the formula, which
the interface renders as `n = c/v`. The one lost citation is not caused by the
rebuild: the model wrote `p. 11 7`, with a space inside the page number, on a
page the vision pass never touched and whose text is byte-identical in both
indexes.
 
No latency comparison is published between these two runs. The network failed
completely for an hour that morning (R-16), and this document already states
that a single measurement is not a latency.
 
### Grounding, before and after, on a question the book cannot answer
 
The book defines heat and never defines temperature: zero occurrences of
*hotness*, *coldness*, *kelvin* or *celsius* across the whole corpus. Asked
for the difference between the two, the correct grounded behaviour is to give
the book's definition of heat and say the book does not define temperature.
 
On the old index the English answer supplied a hedged definition anyway. On
the rebuilt index it states plainly that *the text does not define temperature
on its own*. The Kinyarwanda answer on the old index went further and supplied
both a definition and a unit, neither of which exists in the corpus; it has
not been re-measured on the new index. Recorded as R-31.
 
## The system and the model fail in different places
 
The two runs separate cleanly, and that separation is the main result.
 
**What does not depend on the model held in both runs.** The refusal gate was
exact: 27/27 and 3/3 locally, 20/20 bilingually, no error in either direction.
Read `20/20 bilingually` with care: those twenty items are written in English
and ask for a Kinyarwanda answer. Questions **written** in Kinyarwanda were
not covered by any set until 8 December, and all of them were refused until
the normalisation step existed (R-29).
Retrieval found the right unit in 26 of 27 and 18 of 20. Citation format held
at 25/27 and 20/20. These are properties of the index, the gate and the prompt.
 
**What depends on the model diverged sharply.** The instruction *"exactly one
citation, at the end"* was followed 7 times out of 27 by the local model and 20
out of 20 by the cloud model; one local answer carried eight citations. Median
latency differed by a factor of fifty, 151 s against 3 s.
 
### Defects measured in the local model's output
 
| | Count |
|---|---|
| Corrupted text (`let'`-type breakage, mangled unit titles) | 16/27 |
| Invented a learner turn and answered it | 3/27 |
| Hit the generation ceiling, one degenerating into repeated dots | 2/27 |
| Physics or arithmetic errors **(author's reading, pending teacher review)** | 6/27 |
 
The physics errors are listed rather than summarised, because a count without
the cases is not checkable:
 
- *Why is electrical power transmitted at high voltage?* — "P = 10² × 2 = 20 W".
  It is 200 W.
- *What is latent heat of fusion?* — "a temperature of -6 degrees Celsius
  (6°C)", then "the ice does not immediately get warmer, it stays at -6°C until
  it melts at 0°C". Ice warms from -6°C to 0°C; the plateau is at 0°C.
- *What is total internal reflection?* — "the formula for the critical angle
  which is 0°/1.5 = 41.5°". The formula is not a formula.
- *What is the difference between heat and temperature?* — conflates precisely
  the two quantities the question asks to distinguish.
- *Why does a car tend to skid when taking a bend too fast?* — "not strong
  enough to overcome the force of gravity". Gravity is not the relevant force.
- *Name three passive electronic components.* — does not answer the question
  asked, invents an LED circuit, and lists "resistor, capacitor, resistor".
 
These six are the author's own reading and are marked as such. Confirming or
overturning them is exactly what the teacher raters were recruited for.
 
## A failure mode the metrics did not catch
 
Two of the twenty bilingual answers are refusals written in prose, each with a
citation attached. Asked why the moon does not fall to Earth, the tutor replied
— in Kinyarwanda — that the topic is not in the Senior 3 syllabus, and then
cited *Unit 5, Atmospheric Pressure, printed page 82*. The answer is 79 tokens
against a median of 365. Both cases scored `has_citation` true, and one scored
`unit_ok` true: by the metrics, a non-answer was a correctly grounded answer.
 
Tracing it through every layer is more useful than the count. The textbook
covers the physics under *artificial satellite* (Unit 1, printed page 13); the
learner said *moon*, a word absent from the entire corpus. The gate admitted the
question — because it was long, not because it was understood. Retrieval
returned Unit 5. The model, reading off-topic passages, correctly reported that
it could not answer. It then cited the off-topic passage. Every layer did what
it was built to do and the result still misleads a learner. Recorded as R-25
and R-26.
 
## What this evaluation does not establish
 
- **No Kinyarwanda quality claim**, for the reason given above.
- **No teacher rating and no inter-rater agreement.** Neither rater replied
  within the window; the rubric scores above are the author's own and are
  labelled as such.
- **The refusal thresholds are fitted to the calibration set.** `MIN_COVERAGE`
  was set to 0.70 because one evaluation question scores 0.71. On a disjoint
  odd/even split the gate makes zero errors on the half it was fitted to and
  three on the half it never saw. With 28 out-of-syllabus questions rather than
  the original three, **no setting of the three signals achieves zero errors**
  — the best is one. The earlier zero-error result was an artefact of having
  only three negatives. See R-21 and `04_evaluation_protocol.md`.
- **The out-of-syllabus questions are not hard enough.** Twenty-five of the
  twenty-eight were written by the author from terms first verified absent from
  the corpus, which guarantees the lexical signal catches them and flatters it
  (R-22).
- **Sixty pages of the corpus are a model's transcription.** The vision pass
  replaces the text of a damaged page with what a vision model read on the
  image. Three of the sixty were verified by hand against photographs of the
  printed book; fifty-seven were not (R-30).
- **One model, one subject, one book.** Nothing here shows the thresholds
  transfer to chemistry or to another grade. Measured: BM25 means rose from
  6.31 to 15.46 between a 111-chunk and a 395-chunk index, so that signal does
  not transfer at all (R-20).
 
## Inter-rater agreement
 
Not produced. Neither of the two teacher raters replied within the project
window. The thirty curriculum answers carry the author's own rubric scores and
are labelled self-assessed throughout.
 
## Quality gap, cloud vs local
 
On the mechanical measures the gap is already decisive: prompt adherence 20/20
against 7/27, latency 3 s against 151 s. On correctness, six of twenty-seven
local answers contain a physics or arithmetic error by the author's reading.
 
The conclusion for deployment is not about speed. 151 seconds would be bearable
for a learner with no connectivity. **A tutor that is wrong about physics once
in five is not deployable at any latency**, and that is the finding that governs
the recommendation in `08_recommendation_memo.md`.
 