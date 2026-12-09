# Work plan
 
## Scope decision
 
**Subject and level:** Senior 3 Physics, Rwandan Competence-Based Curriculum.
 
Chosen because the S3 Physics Student's Book contains **exactly 10 units**,
is digitised, and contains both tables and equations — satisfying the brief
literally. It is also the terminal year of the Ordinary Level cycle, so the
learning stakes are real and past national examination papers exist for
evaluation.
 
**Corpus:** three REB documents (see `docs/sources/RESOURCES.md`).
 
## Nominal 10-day plan
 
The brief asks for a ten-day plan. The actual window, from discovering the
posting to the submission deadline of 10 December, is **nine days**, worked
solo, with two full days and three evenings remaining at the time of writing.
The nominal plan is given first because the brief asks for it; the real
schedule follows, and the difference between the two is the point.
 
| Day | Milestone | Done when |
|---|---|---|
| 1 | Corpus acquired, extraction quality measured, evaluators recruited | 3 PDFs fetched; equation damage quantified; outreach sent |
| 2 | Vertical slice: one unit, ingest → retrieve → answer → cite | a grounded answer with a correct page citation |
| 3 | Full ingestion, 10 units, vision pass on damaged pages | index built over all 223 pages |
| 4 | Pedagogical prompt, refusal behaviour, trilingual output | hint precedes answer; out-of-syllabus questions refused |
| 5 | Web app, language selector, Firebase auth with 3 roles | a non-technical user can complete a session |
| 6 | Usability test with 3 non-technical users | 3 sessions observed, findings written up |
| 7 | Evaluation: 30 curriculum questions, rubric, 20 bilingual items, 3 models | results table complete |
| 8 | Red team: 25 adversarial prompts, guardrails, re-test | before/after comparison |
| 9 | Teacher evaluation with 2 raters, inter-rater agreement; cost model | agreement statistic reported |
| 10 | Repo handover, 7-minute demo, 2-page memo | a new developer runs it in 30 minutes |
 
## Actual progress, as of 4 December
 
Three days spent, and not on the nominal plan. Roughly half the elapsed time
went to failures that the plan did not foresee, each now recorded in
`02_risk_register.md` with the measurement that exposed it: a Python
environment installed into the wrong virtual environment, a retired model
name, a hidden Hugging Face network call on every start, a citation offset
that pointed six pages away from the truth, a free-tier quota of twenty
requests per day against an evaluation needing hundreds, and a 2016 GPU whose
CUDA build no longer runs current models.
 
| Component | State |
|---|---|
| Corpus, extraction, equation damage measured | done — 223 pages; 60 repaired by vision transcription on 8 December, after the discovery that the pass had never run (R-02) |
| Unit-map derivation | done — generic, validated on four REB subjects (physics 10/10, chemistry 10/10, maths 14/14, biology 12/12) |
| Printed-page citation offset | done — measured per document, verified by hand against the printed book |
| Full index, 10 units | done — 439 chunks after the vision pass, 395 before, dense embeddings built in 83 s |
| Hybrid retrieval, refusal gate | done — thresholds calibrated on measurement, with the limits stated in R-19 to R-22 |
| Pedagogical prompt, three languages, citation format | done |
| Web application, language and provider selector | done |
| Provider abstraction | Gemini measured; Ollama measured on CPU; Claude not yet tested |
| Evaluation harness | done — resumable, metrics corrected after two defects found (R-23) |
| Evaluation sets | 30 curriculum, 20 bilingual, 25 adversarial, 55 gate-calibration |
| Firebase authentication, three roles | done — exercised end to end on 8 December with three accounts: learner without an account, teacher seeing the source passages, admin seeing index state; `/admin/status` refuses the other two |
| Kinyarwanda validation | **open** — reviewer being recruited (R-04) |
| Teacher rating, usability sessions | **open** — raters being recruited |
| Red-team run, cost model, memo, demo video | **open** |
 
## Remaining schedule, 4 to 10 December
 
Availability is uneven and the plan respects it: two full days at the weekend,
three evenings of three hours, and a deadline on the Thursday.
 
| When | Hours | Work |
|---|---|---|
| Fri 4, remainder | ~4 | Local benchmark over 27 in-syllabus questions; work plan and risk register written while it runs; recruitment messages sent |
| Sat 5 | ~8 | Gemini benchmark (quota forces two model names for 27 questions); red-team run over the 25 adversarial prompts; thresholds recorded in `meta.json` (R-20) |
| Sun 6 | ~8 | Claude benchmark; usability sessions if testers have replied; `05_evaluation_results.md` and `07_cost_latency.md` |
| Mon 7 | 3 | `06_redteam_log.md`; Kinyarwanda review integrated if the reviewer has replied |
| Tue 8 | 3 | `08_recommendation_memo.md` |
| Wed 9 | 3 | Demo video; bilingual READMEs; Hugging Face Space; repository pushed public |
| Thu 10 | — | Final check against the brief, application submitted |
 
**What Tuesday 8 actually held.** The memo was already written, so the day went
to defects found by testing rather than to the plan: the vision pass had never
run (R-02), questions written in Kinyarwanda or French were all refused (R-29),
the history crossed a sign-in on a shared device (R-03), and the interface
would have destroyed the repaired formulas on display. Each is recorded with
the measurement that exposed it. The pattern of the whole project held to the
end: more time went to what measurement revealed than to what the plan
foresaw.
 
## De-scoping plan
 
The brief asks what would be cut if two days were lost. Three days of the nine
have already gone to the failures listed above, so the reduction below is not
hypothetical — it is being applied. In order:
 
1. **Native mobile application → installable PWA.** The brief asks for a mobile
   build; a responsive installable PWA delivers the learner-facing requirement
   (works on a mid-range phone browser, installable, offline-capable shell) at
   roughly a fifth of the cost of a React Native build and store pipeline.
2. **On-device generation → offline reading plus pre-computed Q&A.** Measured
   local-model performance on representative hardware does not support
   on-device generation (see `05_evaluation_results.md`). Offline mode ships
   the chapters, the retrieval index and validated answers, and is **labelled
   as such in the interface** rather than silently degrading.
3. **Usability testing reduced** from a formal protocol to 3 observed sessions
   with written findings.
4. **French and Kinyarwanda left unevaluated.** Both are delivered in the
   interface and in generation and declared exploratory. **English alone is
   evaluated.** This is wider than planned: the fallback below was triggered
   on 7 December.
 
### Decisions taken in advance, not improvised
 
Two outcomes are outside the author's control, so the response to each is
fixed now rather than decided under pressure on the last evening.
 
- **If no Kinyarwanda reviewer replies by Sunday evening:** Kinyarwanda ships
  in the interface and in generation, every string marked an unvalidated draft
  in the application itself, and **every evaluation claim about Kinyarwanda is
  withdrawn** rather than softened. An unverified claim about a low-resource
  language is worse than an admitted gap.
  **Triggered on 7 December.** No reviewer replied. Twenty Kinyarwanda answers
  were generated and are published as raw output in `eval/bilingual_gemini.csv`;
  a review workbook covering nine interface strings and a six-answer sample sits
  ready in `review/kinyarwanda_review.xlsx` for whoever reviews it next. The
  application now shows an unvalidated-draft banner whenever Kinyarwanda is
  selected. No quality claim is made about the language anywhere in this
  repository.
- **If no teacher rater replies by Monday evening:** the inter-rater agreement
  statistic is dropped, the thirty curriculum answers are published with the
  author's own rubric scores, and they are labelled as self-assessed.
 
### Ingestion order if time runs out further
 
Measured equation damage per unit gives a cost-free ordering. Units 3, 9 and 10
have **zero** damaged pages and index perfectly with no vision pass:
 
```
Priority 1 (no vision needed): units 3, 9, 10
Priority 2 (light damage):     units 7, 8, 5
Priority 3 (heavy damage):     units 1, 2, 4, 6
```
 
A working, demonstrable system exists after Priority 1 alone. This was in fact
the state of the index for the first two days, and it produced a measured
failure worth keeping in the record: with only three of ten units indexed, six
questions drew confident answers citing the wrong chapter, because the gate
admitted them and the correct chapter was not there to retrieve. A partial
corpus does not weaken grounding, it makes grounding lie.
 
## Critical path
 
Recruitment of the Kinyarwanda reviewer and the two teacher-raters is the only
work not under the author's control; latency is typically 3-5 days against six
remaining. It was therefore started before any code, and the fallback for each
is fixed above.
 