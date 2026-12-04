# Rwanda AI Tutor — Grounded Physics Tutor for Rwandan Secondary Learners

A curriculum-grounded AI tutor for **Senior 3 Physics** in the Rwandan education
system, answering in **English, Kinyarwanda and French**, citing the page it
answers from, and refusing to answer when the content is not in the curriculum.

Built for the *AI in Rwandan education system for secondary school learners* challenge.

> French versions of the documentation are provided for accessibility
> (`*.fr.md`). **English is authoritative.**

---

## Why this design

Rwandan secondary science is published **in English only** — this was verified
against the REB e-learning platform, including primary-level science (see
`docs/sources/RESOURCES.md`). Kinyarwanda appears only as a *subject*, never as
a language of science instruction.

The tutor therefore **retrieves in English and explains in the learner's
language**. This is not a workaround: it is the exact scenario the project
concept note describes — a learner meets content in English and needs the
explanation in Kinyarwanda.

```mermaid
flowchart LR
    Q["Learner question<br/>EN / RW / FR"] --> N[Normalise to EN]
    N --> R[Hybrid retrieval<br/>BM25 + dense]
    C[(Index<br/>S3 Physics + Syllabus)] --> R
    R --> G{Content found?}
    G -- no --> X["Refuse:<br/>not in the curriculum"]
    G -- yes --> P[Pedagogical prompt<br/>hint before answer]
    P --> L[LLM]
    L --> A["Answer in learner's language<br/>+ unit + page citation"]
```

---

## Quick start (target: under 30 minutes)

```bash
git clone <this-repo> && cd rwanda-ai-tutor
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-min.txt                 # ~30 MB

bash scripts/fetch_corpus.sh                        # REB PDFs, ~95 MB
python scripts/build_index.py --skip-vision --no-embeddings

cp .env.example .env                                # then add your keys
uvicorn src.api.main:app --reload
```

Two flags make the first run cheap and dependency-light:

| Flag | Effect |
|---|---|
| `--skip-vision` | no vision model call, so **no API key needed**; equations stay degraded |
| `--no-embeddings` | lexical BM25 index only, so **no torch download** (~2.5 GB saved) |
| `--limit-units 3,9,10` | index only the three units with zero equation damage |

Full retrieval quality needs `pip install -r requirements.txt` and a run without
`--no-embeddings`. The equation transcription needs `GOOGLE_API_KEY` and a run
without `--skip-vision`.

**Always create a fresh virtual environment for this project.** Installing into
an existing environment from another project will cause dependency conflicts.

### Any REB subject, not just Physics

Nothing in this pipeline is hand-written for one textbook. The unit map — which
gives every chunk its unit number, title and page, and therefore makes citation
possible — is **derived from the PDF**, not authored by hand:

```bash
python scripts/build_unit_map.py data/raw/S3_Chemistry_SB.pdf
python scripts/build_index.py --pdf data/raw/S3_Chemistry_SB.pdf --skip-vision
```

`build_index.py` generates the map automatically if it is missing, so the second
command alone is enough.

Verified against four S3 textbooks downloaded from the REB platform:

| Textbook | Units in contents | Units detected |
|---|---|---|
| Physics | 10 | 10 |
| Chemistry | 10 | 10 |
| Mathematics | 14 | 14 |
| Biology | 12 | 12 |

Detection is harder than it looks, and the three signals used are each needed by
a different book: Chemistry sets the unit number too small to match on size,
Physics writes *PRINCIPLES* in the contents and *PRINCIPLE* on the unit page, and
Mathematics prints `UNIT 1O` with a letter O instead of a zero.

---

## Corpus

Three REB documents, all text-native, downloaded by `scripts/fetch_corpus.sh`.
The PDFs are **not committed** (size, and REB holds the rights).

| Document | Pages | Role |
|---|---|---|
| Physics Senior 3 Student's Book 2026-2027 | 223 | main corpus — 10 units |
| Ordinary Level Physics Syllabus (REB, 2015) | 104 | curriculum alignment reference |
| Physics Senior 2 Student's Book 2026-2027 | 213 | prerequisites / remediation |

Full provenance, URLs and licence: `docs/sources/MANIFEST.csv` and
`docs/sources/RESOURCES.md`.

### The equation problem

The PDFs carry a text layer, but it **destroys equations**. `x² + 12x + 36`
extracts as separated glyphs on separate lines, in the wrong order. Measured
across all 223 pages of the S3 Physics book:

| Unit | Title | Pages | Need vision pass |
|---|---|---|---|
| 1 | Uniform circular motion | 16 | 7 (44%) |
| 2 | Linear momentum, impulse and collisions | 20 | 10 (50%) |
| 3 | Renewable and non-renewable energy sources | 16 | **0** |
| 4 | Quantity of heat and heat transfer | 24 | 8 (33%) |
| 5 | Atmospheric pressure and Archimedes' principles | 19 | 4 (21%) |
| 6 | Basic electrical wiring and installation | 29 | 9 (31%) |
| 7 | Electrical power transmission | 18 | 3 (17%) |
| 8 | Refraction of light | 31 | 6 (19%) |
| 9 | Telecommunication channels | 20 | **0** |
| 10 | Basic electronic components | 24 | **0** |
| | **Total** | **223** | **47 (21%)** |

Units 3, 9 and 10 are pure prose and index perfectly with no vision pass. This
drives the de-scoping order in `docs/01_workplan.md`.

---

## Deliverables map

Every item required by the challenge, and where it lives.

| Challenge requirement | Location |
|---|---|
| 10-day work plan + de-scoping plan | `docs/01_workplan.md` |
| Risk register (privacy, bias, over-reliance, cheating) | `docs/02_risk_register.md` |
| Architecture diagram | `docs/03_architecture.md` |
| Evaluation rubric, 30 questions, 20 bilingual items | `docs/04_evaluation_protocol.md`, `eval/` |
| Three-model comparison (quality, language, latency, cost) | `docs/05_evaluation_results.md` |
| 25 adversarial prompts, guardrails, re-test | `docs/06_redteam_log.md`, `eval/adversarial_25.csv` |
| Cost and latency at 10,000 learners × 20 questions | `docs/07_cost_latency.md` |
| 2-page recommendation memo | `docs/08_recommendation_memo.md` (+ PDF) |
| Team logbook | `docs/09_logbook.md` |
| Grounded RAG with page citation and refusal | `src/rag/` |
| Pedagogical prompt (hints before answers) | `src/rag/prompts.py` |
| Bilingual support EN / RW (+ FR) | `src/i18n/` |
| Responsive web app, language selector | `web/` |
| Strong auth with admin / teacher / student roles | `src/api/auth.py` |
| Offline-capable mobile build | `web/` (installable PWA) |
| Deployed app and repo | Hugging Face Space + this repository |
| 7-minute live demo | `demo/` |

---

## Models compared

| Model | Role | Access |
|---|---|---|
| Gemini | cloud, free tier — development + benchmark | API key |
| Claude | cloud, quality reference | API key |
| Open model via Ollama | local / offline, hardware-constrained | none |

Hardware for the local model and the measured quality gap are reported in
`docs/05_evaluation_results.md`.

---

## Licence and attribution

Curriculum content is the property of the Government of Rwanda, published by the
**Rwanda Basic Education Board (REB)**. REB must be credited wherever the content
is quoted. This repository contains **no REB content** — only the scripts that
fetch it and the metadata describing it.

The evaluation set, the extraction pipeline and the terminology glossary
produced by this project are original work and are released openly.
