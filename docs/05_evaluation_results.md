# Evaluation results

Produced by `python scripts/run_eval.py --providers gemini,claude,ollama`.
Raw output: `eval/results.csv`.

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

## Results

> Fill after the benchmark run.

| Metric | Gemini | Claude | Local |
|---|---|---|---|
| Mean rubric score (/12) | | | |
| Correct refusal on out-of-syllabus (/5) | | | |
| Citation present (/30) | | | |
| Kinyarwanda quality (/2, native rater) | | | |
| Median latency (s) | | | |
| Cost per 1,000 questions | | | |

## Inter-rater agreement

| | |
|---|---|
| Raters | |
| Items double-rated | |
| Cohen's kappa | |

## Quality gap, cloud vs local

> State plainly what the local model can and cannot do, per language.
