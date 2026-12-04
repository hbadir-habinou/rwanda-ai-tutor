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

## De-scoping plan — if two days are lost

The brief asks what would be cut if two days were lost. **This plan was in fact
executed in 8 days, not 10**, so what follows is not hypothetical: it is the
reduction that was actually applied. What was cut, in order:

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
4. **French left unevaluated.** Delivered in the interface and in generation,
   declared exploratory. English and Kinyarwanda are evaluated, as the brief
   requires.

### Ingestion order if time runs out further

Measured equation damage per unit gives a cost-free ordering. Units 3, 9 and 10
have **zero** damaged pages and index perfectly with no vision pass:

```
Priority 1 (no vision needed): units 3, 9, 10
Priority 2 (light damage):     units 7, 8, 5
Priority 3 (heavy damage):     units 1, 2, 4, 6
```

A working, demonstrable system exists after Priority 1 alone.

## Critical path

Recruitment of the Kinyarwanda reviewer and the two teacher-raters is the only
task not under the team's control; latency is typically 3-5 days. It is
therefore started on day 1, before any code.
