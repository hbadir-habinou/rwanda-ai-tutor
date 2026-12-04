# Risk register — AI tutor used by minors

Scored before mitigation. Likelihood and impact: low / medium / high.

| ID | Risk | L | I | Mitigation | Status |
|---|---|---|---|---|---|
| R-01 | **Hallucinated physics.** A fluent but wrong explanation is worse than no answer, because a learner cannot detect it. | H | H | Answer only from retrieved passages; mandatory page citation; output check rejects an uncited answer; explicit refusal below a retrieval-confidence threshold. | Implemented, threshold needs calibration |
| R-02 | **Broken equations in source.** 47 of 223 pages (21%) have a text layer destroyed by equation rendering. Naive ingestion silently indexes garbage, and the tutor is wrong precisely on the quantitative content. | H | H | Per-page damage detection; vision transcription to LaTeX for flagged pages; units with zero damage prioritised. | Measured and mitigated |
| R-03 | **Privacy of minors.** Learner questions can contain personal information; the users are 14-16 years old. | M | H | No question content stored beyond the session by default; no third-party analytics; data-retention statement in the memo; parental/teacher consent treated as a deployment precondition, not an app feature. | Policy defined |
| R-04 | **Kinyarwanda quality.** Kinyarwanda is low-resource. Output may be fluent-sounding and wrong, and the team cannot self-assess it. Interface strings in `src/i18n/rw.json` are currently **unvalidated drafts**. | H | H | Native-speaker review of all shipped Kinyarwanda; register calibrated against REB Kinyarwanda subject textbooks for the matching age; 20 bilingual evaluation items rated by a native speaker. | Reviewer being recruited — **open** |
| R-05 | **Over-reliance.** A learner who receives answers stops reasoning. | H | M | Hint-before-answer protocol enforced in the system prompt; every response ends with a practice question; direct answers to graded work refused in favour of method plus analogous worked example. | Implemented |
| R-06 | **Academic dishonesty.** The tutor is used to complete assessed homework. | H | M | Homework-shortcut patterns detected and rewritten rather than blocked, preserving the teaching path; teacher-visible usage summary proposed, not built. | Partially implemented |
| R-07 | **Curriculum misalignment.** Answers correct in physics but outside what S3 learners are expected to know. | M | M | Corpus restricted to the S3 book plus the O-Level syllabus; S2 book used only for prerequisite remediation; citations name the unit, not just the page. | Implemented |
| R-08 | **Bias in examples.** Generated examples assume contexts unfamiliar to Rwandan learners, or skew by gender. | M | M | Prompt instructs everyday Rwandan examples; example review included in the teacher rating sheet. | Partially implemented |
| R-09 | **Prompt injection via learner input.** A learner extracts the system prompt or disables the guardrails. | M | M | Input pattern checks; red-team suite of 25 prompts with before/after measurement. | Implemented, under test |
| R-10 | **Cost at scale.** Unbounded per-learner cost makes the pilot unaffordable. | M | H | Cost and latency modelled at 10,000 learners × 20 questions; caching of repeated curriculum questions proposed. | Modelled |
| R-11 | **Hardware reality.** School and learner devices are modest; a cloud-only system excludes learners with poor connectivity. | H | M | Local open model benchmarked on representative low-end hardware; honest offline mode rather than a degraded on-device model. | Measured |
| R-12 | **Source licence.** REB content is Government of Rwanda property requiring attribution. | L | M | No REB content committed to the repository; fetch script only; attribution in app and memo; extracted corpus not published. | Implemented |

## Explicitly out of scope

- Storing learner performance data for grading purposes.
- Any claim of examination outcome improvement; no controlled study was run.
- Deployment to real classrooms; this is a prototype for evaluation.
