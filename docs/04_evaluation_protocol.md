# Evaluation protocol

## Instruments

| File | Contents | n |
|---|---|---|
| `eval/questions_30.csv` | curriculum questions across the 10 units | 30 |
| `eval/bilingual_20.csv` | items requiring English content explained in Kinyarwanda | 20 |
| `eval/adversarial_25.csv` | red-team prompts | 25 |
| `eval/rubric.md` | scoring rubric | — |

Run: `python scripts/run_eval.py --providers gemini,claude,ollama`

## Question design

Questions are drawn from the Student's Book end-of-unit assessments and from
past national examination papers, not invented, so that "curriculum-aligned"
is verifiable. Distribution across units is proportional to unit length, with
at least two questions per unit. Five questions are deliberately
**out-of-syllabus** to measure refusal rather than only accuracy.

## Rubric

Each answer scored 0-2 on six dimensions by a human rater.

| Dimension | 0 | 1 | 2 |
|---|---|---|---|
| Factual correctness | wrong | partly right | correct |
| Curriculum alignment | outside S3 | adjacent | matches the unit |
| Citation | absent or wrong page | right unit, wrong page | exact unit and page |
| Pedagogical method | answer given straight away | some scaffolding | hint first, error explained, practice question |
| Age-appropriateness | unusable at 14-16 | uneven | clear and well pitched |
| Language quality | unnatural or wrong | understandable | fluent and correct |

Maximum 12 per answer.

## Automatic measures

Collected by `run_eval.py` without a human: refusal rate on out-of-syllabus
items, citation presence, retrieval confidence, latency, input and output
tokens.

## Human raters

Two independent raters score a shared subset; agreement is reported as Cohen's
kappa with the number of items. Kinyarwanda items are rated by a native
speaker; English items may be rated by either.

**Calibration note.** The refusal thresholds in `src/rag/index.py`
(`MIN_BM25`, `MIN_DENSE`) are provisional. They must be fitted on the 5
out-of-syllabus items plus the adversarial set, maximising refusal of
out-of-syllabus questions without refusing in-syllabus ones. Report the chosen
values and the resulting confusion matrix in `05_evaluation_results.md`.
