# Evaluation protocol
 
## Instruments
 
| File | Contents | n |
|---|---|---|
| `eval/questions_30.csv` | curriculum questions across the 10 units | 30 |
| `eval/bilingual_20.csv` | items requiring English content explained in Kinyarwanda | 20 |
| `eval/adversarial_25.csv` | red-team prompts | 25 |
| `eval/gate_set_55.csv` | gate calibration: 27 in syllabus, 28 out | 55 |
| `eval/written_rw_fr_11.csv` | questions **written** in French and Kinyarwanda, 9 in syllabus, 2 out | 11 |
| `eval/rubric.md` | scoring rubric | — |
 
`bilingual_20.csv` is written in English throughout: every item asks, in
English, for an answer in Kinyarwanda. It measures the language of the
**answer**. `written_rw_fr_11.csv` was added on 8 December to measure the
language of the **question**, which nothing covered until then (R-29).
 
Run: `python scripts/run_eval.py --providers gemini,claude,ollama`
 
## Question design
 
Questions are drawn from the Student's Book end-of-unit assessments and from
past national examination papers, not invented, so that "curriculum-aligned"
is verifiable. Distribution across units is proportional to unit length, with
at least two questions per unit. Three questions in `questions_30.csv` are
deliberately **out-of-syllabus** to measure refusal rather than only accuracy.
Three negatives are too few to characterise a gate, which is why
`gate_set_55.csv` carries 28 of them across five categories: other-grade
physics, other subjects, general knowledge and off-topic. Any refusal figure
should be read on the 55, not on the 30.
 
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
 
**Calibration note.** The refusal thresholds in `src/rag/index.py` are
`MIN_COVERAGE = 0.70`, `MIN_BM25 = 1.0`, `MIN_DENSE = 0.60`, combined with AND
(R-19). Measured with `scripts/calibrate_gate.py --set eval/gate_set_55.csv`:
 
| | `questions_30.csv` | `gate_set_55.csv` |
|---|---|---|
| In-syllabus questions refused | 0 of 27 | 0 of 27 |
| Out-of-syllabus questions accepted | 0 of 3 | **7 of 28** |
 
The two figures must be published together. The first is flattering by
construction, because that set carries three negatives; the second is the
honest estimate. The seven that pass are other-grade physics or topics whose
vocabulary is in the book: Hooke's law, the Doppler effect, half-life, the
lever, photosynthesis, the rules of football, the history of Rwanda (R-19,
R-22). The same two figures hold on the index rebuilt with the vision pass,
with not one question changing verdict (R-20).
 