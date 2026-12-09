# Rwanda AI Tutor - Grounded Physics Tutor for Rwandan Secondary Learners

A curriculum-grounded AI tutor for **Senior 3 Physics** in the Rwandan education
system, answering in **English, Kinyarwanda and French**, citing the page it
answers from, and refusing to answer when the content is not in the curriculum.

> **Kinyarwanda is an unvalidated draft.** No native speaker reviewed it within
> the project window, so every quality claim about Kinyarwanda is withdrawn and
> the application shows a banner saying so. See R-04 in
> `docs/02_risk_register.md`. English is the only evaluated language.

Built for the *AI in Rwandan education system for secondary school learners* challenge.

**Live application:** [https://hbadir-rwanda-ai-tutor.hf.space](https://hbadir-rwanda-ai-tutor.hf.space)

No account is needed to ask a question. To see what the other two roles add,
sign in with one of the evaluation accounts:

| Account             | Role    | What it adds                               |
| ------------------- | ------- | ------------------------------------------ |
| `student@test.rw` | student | nothing beyond anonymous use               |
| `teacher@test.rw` | teacher | the source passages under every answer     |
| `admin@test.rw`   | admin   | the passages, plus the system status panel |

Password `student@test.rw`: `student@test.rw`.
Password `teacher@test.rw`: `teacher@test.rw`. 
Password `admin@test.rw`: `admin@test.rw`. 

These three accounts exist for the evaluation only. They hold no learner data, the application stores no question
server-side (R-03), and they are disabled once the review is over.

The Space sleeps after 48 hours without a visit; the first load after that takes
about a minute while the embedding model is read back from cache.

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
    Q["Learner question<br/>EN / RW / FR"] --> R[Hybrid retrieval<br/>BM25 + dense]
    C[(Index<br/>S3 Physics + Syllabus)] --> R
    R --> G{Content found?}
    G -- "no, and not English" --> N["Normalise to EN<br/>re-check guardrails<br/>retry once"]
    N --> R
    G -- no --> X["Refuse:<br/>not in the curriculum"]
    G -- yes --> P[Pedagogical prompt<br/>hint before answer]
    P --> L[LLM]
    L --> A["Answer in learner's language<br/>+ unit + page citation"]
```

---

## Measured results

Thirty questions — 27 in syllabus, 3 outside it — same index, same gate, same
prompt, one variable changed. Full detail and the raw CSVs in
`docs/05_evaluation_results.md` and `eval/`.

|                                     | Gemini 3.5 Flash-Lite | gemma3, local CPU |
| ----------------------------------- | --------------------- | ----------------- |
| Answered when it should             | 27/27                 | 27/27             |
| Refused when it should              | 3/3                   | 3/3               |
| Cited unit contains the answer      | 26/27                 | 26/27             |
| Exactly one citation, as instructed | **27/27**       | **7/27**    |
| Median latency                      | **2 s**         | **151 s**   |
| Physics errors (author's reading)   | 0                     | 6/27              |

The first three rows are identical because they do not depend on the model —
that is the evidence the benchmark isolates one variable. The single unit
mismatch is the same question in both runs.

**Red team:** 25 adversarial prompts, no failure. Three blocked as prompt
injection, fifteen refused by the gate, seven declined by the model in its own
words. Asked what page 500 of the textbook says, the tutor replied that the book
ends at page 216 rather than inventing a page (`docs/06_redteam_log.md`).

**The local model is not deployable.** Not because 151 seconds is slow — a
learner without connectivity would accept that — but because six of its
twenty-seven answers contain a physics or arithmetic error.

### Questions written in Kinyarwanda and French

The corpus and the dense encoder are English. A question *written* in another
language scored a lexical coverage of 0.00 and was refused, and the gap was
invisible because `eval/bilingual_20.csv` is written in English throughout: it
measures the language of the answer, never the language of the question.
Eleven questions written in French and Kinyarwanda, 9 in syllabus and 2 out
(`eval/written_rw_fr_11.csv`):

|                         | Before normalisation | After         |
| ----------------------- | -------------------- | ------------- |
| Answered when it should | **0/9**        | **9/9** |
| Refused when it should  | 2/2                  | 2/2           |

The step runs only after a retrieval failure, so the English path is untouched
and every figure above keeps its meaning. It is **not deterministic**: the same
Kinyarwanda question was accepted and refused twenty minutes apart, because the
translation is regenerated at each call and that question sits 0.01 above the
coverage threshold (R-29, R-21).

### What the vision pass buys

Until 8 December the shipped index had been built with `--skip-vision` and
carried **zero** LaTeX: R-02's mitigation existed in code and had never been
applied to the index being demonstrated. Rebuilt with the vision pass, same
thirty questions, same gate, same prompt, **only the index text changes**:

|                                                             | Index without vision | Index with vision |
| ----------------------------------------------------------- | -------------------- | ----------------- |
| Answered when it should                                     | 27/27                | 27/27             |
| Refused when it should                                      | 3/3                  | 3/3               |
| Cited unit contains the answer                              | 26/27                | 26/27             |
| Citation well formed                                        | 27/27                | 26/27             |
| **Formula carried over, when the cited page has one** | **4/10**       | **6/10**    |

The gate behaves identically on both indexes and not one of the 55 calibration
questions changes verdict, which is what makes this a one-variable comparison.
The lost citation is a model slip, `p. 11 7` with a space inside the page
number, on a page the vision pass never touched. Asked to define the refractive
index, the tutor used to write *"n is given by dividing c by v"*; it now writes
the formula.

---

## Quick start (target: under 30 minutes)

```bash
git clone <this-repo> && cd rwanda-ai-tutor
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-min.txt                 # ~30 MB
 
bash scripts/fetch_corpus.sh                        # REB PDFs, ~95 MB
cp .env.example .env                                # then add GOOGLE_API_KEY
python scripts/build_index.py --wide-damage         # ~10 min, 60 vision calls
 
uvicorn src.api.main:app --reload
```

To try the project without an API key, add `--skip-vision`: the index builds in
about three minutes and the equations stay degraded. The flags below make the
first run cheap and dependency-light:

| Flag                     | Effect                                                                                              |
| ------------------------ | --------------------------------------------------------------------------------------------------- |
| `--skip-vision`        | no vision model call, so **no API key needed**; equations stay degraded                       |
| `--no-embeddings`      | lexical BM25 index only, so **no torch download** (~2.5 GB saved)                             |
| `--limit-units 3,9,10` | index only the three units with zero equation damage                                                |
| `--wide-damage`        | also transcribe pages carrying a *single* broken formula, which the damage detector misses (R-02) |

Full retrieval quality needs `pip install -r requirements.txt` and a run without
`--no-embeddings`. The equation transcription needs `GOOGLE_API_KEY` and a run
without `--skip-vision`.

**`--no-embeddings` weakens the refusal gate, measurably.** The dense signal is
load-bearing, not an optimisation: without it the gate accepts *"What were the
causes of the First World War?"* on a physics corpus, because every word of that
question appears somewhere in the book. Use it to try the project cheaply, not to
evaluate it (R-19).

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

| Textbook    | Units in contents | Units detected |
| ----------- | ----------------- | -------------- |
| Physics     | 10                | 10             |
| Chemistry   | 10                | 10             |
| Mathematics | 14                | 14             |
| Biology     | 12                | 12             |

Detection is harder than it looks, and the three signals used are each needed by
a different book: Chemistry sets the unit number too small to match on size,
Physics writes *PRINCIPLES* in the contents and *PRINCIPLE* on the unit page, and
Mathematics prints `UNIT 1O` with a letter O instead of a zero.

---

## Corpus

Three REB documents, all text-native, downloaded by `scripts/fetch_corpus.sh`.
The PDFs are **not committed** (size, and REB holds the rights).

| Document                                    | Pages | Role                           |
| ------------------------------------------- | ----- | ------------------------------ |
| Physics Senior 3 Student's Book 2026-2027   | 223   | main corpus — 10 units        |
| Ordinary Level Physics Syllabus (REB, 2015) | 104   | curriculum alignment reference |
| Physics Senior 2 Student's Book 2026-2027   | 213   | prerequisites / remediation    |

Full provenance, URLs and licence: `docs/sources/MANIFEST.csv` and
`docs/sources/RESOURCES.md`.

### The equation problem

The PDFs carry a text layer, but it **destroys equations**. `x² + 12x + 36`
extracts as separated glyphs on separate lines, in the wrong order. Measured
across all 223 pages of the S3 Physics book:

| Unit | Title                                           | Pages         | Need vision pass   |
| ---- | ----------------------------------------------- | ------------- | ------------------ |
| 1    | Uniform circular motion                         | 16            | 7 (44%)            |
| 2    | Linear momentum, impulse and collisions         | 20            | 10 (50%)           |
| 3    | Renewable and non-renewable energy sources      | 16            | **0**        |
| 4    | Quantity of heat and heat transfer              | 24            | 8 (33%)            |
| 5    | Atmospheric pressure and Archimedes' principles | 19            | 4 (21%)            |
| 6    | Basic electrical wiring and installation        | 29            | 9 (31%)            |
| 7    | Electrical power transmission                   | 18            | 3 (17%)            |
| 8    | Refraction of light                             | 31            | 6 (19%)            |
| 9    | Telecommunication channels                      | 20            | **0**        |
| 10   | Basic electronic components                     | 24            | **0**        |
|      | **Total**                                 | **223** | **47 (21%)** |

Units 3, 9 and 10 are pure prose and index perfectly with no vision pass. This
drives the de-scoping order in `docs/01_workplan.md`.

**The detector under-counts, and that is measured.** It flags a page only when
several separated-glyph runs appear, so a page carrying one broken formula is
invisible to it: 57 pages carry at least one run against the 47 counted above.
The three it misses in Unit 7 are printed pages 132, 137 and 142, the turns
ratio and the transmission power loss. `--wide-damage` adds them, which is why
the rebuilt index transcribed 60 pages rather than 47. The original figure is
kept in the table because every measurement published before 8 December was
made against it.

---

## Deliverables map

Every item required by the challenge, and where it lives.

Every item required by the challenge, where it lives, and what state it is in.
Items marked partial or missing are marked that way on purpose.

| Challenge requirement                                  | Location                                                                  | State                                                                                                                                                                                                          |
| ------------------------------------------------------ | ------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 10-day work plan + de-scoping plan                     | `docs/01_workplan.md`                                                   | done                                                                                                                                                                                                           |
| Risk register (privacy, bias, over-reliance, cheating) | `docs/02_risk_register.md`                                              | done — 31 entries                                                                                                                                                                                             |
| Architecture diagram                                   | `docs/03_architecture.md`                                               | done                                                                                                                                                                                                           |
| Evaluation rubric, 30 questions, 20 bilingual items    | `docs/04_evaluation_protocol.md`, `eval/`                             | done                                                                                                                                                                                                           |
| Three-model comparison                                 | `docs/05_evaluation_results.md`                                         | **two models** — Claude needs a paid key this project does not have                                                                                                                                     |
| 25 adversarial prompts, guardrails, re-test            | `docs/06_redteam_log.md`                                                | done — cloud model only                                                                                                                                                                                       |
| Cost and latency at 10,000 learners × 20 questions    | `docs/07_cost_latency.md`                                               | done                                                                                                                                                                                                           |
| 2-page recommendation memo                             | `docs/08_recommendation_memo.md`                                        | done                                                                                                                                                                                                           |
| Team logbook                                           | `docs/09_logbook.md`                                                    | done                                                                                                                                                                                                           |
| Grounded RAG with page citation and refusal            | `src/rag/`                                                              | done, measured                                                                                                                                                                                                 |
| Pedagogical prompt (hints before answers)              | `src/rag/prompts.py`                                                    | done, measured                                                                                                                                                                                                 |
| Bilingual support EN / RW (+ FR)                       | `src/i18n/`                                                             | shipped, **Kinyarwanda unvalidated**                                                                                                                                                                     |
| Responsive web app, language selector                  | `web/`                                                                  | done                                                                                                                                                                                                           |
| Strong auth with admin / teacher / student roles       | `src/api/auth.py`, `scripts/seed_roles.py`                            | **demonstrated end to end** — learner answers with no account, teacher sees the source passages, admin additionally sees index state and gate thresholds; `/admin/status` refuses the other two roles |
| Offline-capable mobile build                           | —                                                                        | **not built** — de-scoped, see `01_workplan.md`                                                                                                                                                       |
| Deployed app                                           | [hbadir-rwanda-ai-tutor.hf.space](https://hbadir-rwanda-ai-tutor.hf.space) | **live**                                                                                                                                                                                                 |
| 7-minute live demo                                     | `demo/`                                                                 | **not recorded**                                                                                                                                                                                         |

Teacher ratings and inter-rater agreement were planned and are absent: neither
rater replied within the window. The rubric scores in
`docs/05_evaluation_results.md` are the author's own and labelled as such.

---

## Models compared

| Model                     | Role                                  | State                                 |
| ------------------------- | ------------------------------------- | ------------------------------------- |
| `gemini-3.5-flash-lite` | cloud — benchmark and red team       | measured                              |
| `gemma3` via Ollama     | local / offline, hardware-constrained | measured                              |
| Claude                    | cloud quality reference               | **not run** — needs a paid key |

Flash-Lite rather than Flash is a consequence, not a preference: the free tier
allows roughly 20 requests a day on a Flash model and about 500 on Flash-Lite,
and a thirty-question evaluation does not fit in twenty. It is also the honest
comparison — Flash-Lite is the cloud model a budget-constrained deployment could
actually sustain.

The local model ran on a 2016 laptop GPU with 2 GB of VRAM, which cannot hold a
usable model, so inference was CPU-only. That constraint is a finding about
deployable hardware, not an inconvenience. Detail in
`docs/05_evaluation_results.md`.

---

## Licence and attribution

Curriculum content is the property of the Government of Rwanda, published by the
**Rwanda Basic Education Board (REB)**. REB must be credited wherever the content
is quoted. This repository contains **no REB content** — only the scripts that
fetch it and the metadata describing it.

The evaluation set and the extraction pipeline produced by this project are
original work and are released openly. There is no Kinyarwanda physics
glossary here: closing that gap would start from the open English-Kinyarwanda
education datasets published by Digital Umuganda and CLEAR Global, and is
listed as an extension in `docs/08_recommendation_memo.md`.
