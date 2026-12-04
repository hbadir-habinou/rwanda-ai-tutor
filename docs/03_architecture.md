# Architecture

```mermaid
flowchart TB
    subgraph Ingestion["Ingestion (offline, scripts/build_index.py)"]
        P1[REB PDFs] --> P2[PyMuPDF text]
        P2 --> P3{Text layer<br/>broken?}
        P3 -- "21% of pages" --> P4[Render page PNG<br/>→ vision model → LaTeX]
        P3 -- no --> P5[Chunk ~900 chars]
        P4 --> P5
        P5 --> P6[Metadata:<br/>subject, unit, page]
        P6 --> P7[(BM25 + dense index<br/>files on disk)]
    end

    subgraph Serving["Serving (FastAPI)"]
        Q[Question EN/RW/FR] --> GI[Input guardrails]
        GI --> RET[Hybrid retrieval]
        P7 --> RET
        RET --> TH{Above confidence<br/>threshold?}
        TH -- no --> REF[Refuse:<br/>not in curriculum]
        TH -- yes --> PR[Pedagogical prompt]
        PR --> LLM[Gemini / Claude / Ollama]
        LLM --> GO[Output check:<br/>citation present?]
        GO --> ANS[Answer + unit + page]
    end
```

## Design decisions

**No vector database.** The corpus is ~2,000 chunks, roughly 8 MB of vectors.
Exact search in numpy takes microseconds. A file-based index is reproducible
from a script, versionable, runs locally with no services, and the same files
ship to the device for offline mode. A hosted vector store would add
infrastructure and remove the offline path.

**Firebase for identity, files for retrieval.** Firebase Auth provides
multi-role identity (admin / teacher / student via custom claims) for web and
mobile with no server to run, and Firestore holds users, history and feedback.
Firestore is *not* used for retrieval: it offers vector KNN but no lexical
(BM25) search, and exact term matching is decisive in physics.

**Retrieve in English, explain in the learner's language.** Rwandan secondary
science is published in English only — verified across secondary and primary
(see `sources/RESOURCES.md`). Published work on Kinyarwanda NLP also shows that
general multilingual encoders under-represent Kinyarwanda badly, so indexing
Kinyarwanda directly would degrade retrieval silently. English retrieval keeps
the index reliable; the language layer sits at input and output.

**Refusal as a feature.** Retrieval confidence is measured on raw scores, not
normalised ones: a normalised score always ranks some passage first, even for
an out-of-syllabus question. Below threshold the tutor declines and says so.
