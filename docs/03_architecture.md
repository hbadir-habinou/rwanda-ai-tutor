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
        RET --> NE{Found?}
        NE -- "no, and not English" --> TR[Translate to EN<br/>re-check guardrails<br/>retrieve again]
        TR --> TH
        NE -- yes --> TH{Above confidence<br/>threshold?}
        TH -- no --> REF[Refuse:<br/>not in curriculum]
        TH -- yes --> PR[Pedagogical prompt]
        PR --> LLM[Gemini / Claude / Ollama]
        LLM --> GO[Output check:<br/>citation present?<br/>logged, not blocking]
        GO --> ANS[Answer + unit + page]
    end
```
 
## Design decisions
 
**No vector database.** The corpus is 439 chunks, a few megabytes of vectors.
Exact search in numpy takes microseconds. A file-based index is reproducible
from a script, versionable, runs locally with no services, and the same files
ship to the device for offline mode. A hosted vector store would add
infrastructure and remove the offline path.
 
**Firebase for identity, and for identity only.** Firebase Auth provides
multi-role identity (admin / teacher / student via custom claims) for web and
mobile with no server to run. **Firestore is not used at all.** It was
considered for retrieval and rejected — it offers vector KNN but no lexical
(BM25) search, and exact term matching is decisive in physics — and it is not
used for history either: question history stays in the browser's
`localStorage` and never reaches a server, which is what R-03 requires of a
tool used by minors.
 
**Retrieve in English, explain in the learner's language.** Rwandan secondary
science is published in English only — verified across secondary and primary
(see `sources/RESOURCES.md`). Published work on Kinyarwanda NLP also shows that
general multilingual encoders under-represent Kinyarwanda badly, so indexing
Kinyarwanda directly would degrade retrieval silently. English retrieval keeps
the index reliable; the language layer sits at input and output.
 
**Retrieve first, translate only on failure.** The question goes to the index
as written. Only if nothing is retrieved, and only if the text is not English,
is it translated and retried. The English path therefore costs no extra call
and behaves exactly as measured, while a question written in Kinyarwanda or
French still reaches its passage (R-29).
 
**Refusal as a feature.** Retrieval confidence is measured on raw scores, not
normalised ones: a normalised score always ranks some passage first, even for
an out-of-syllabus question. Below threshold the tutor declines and says so.
 