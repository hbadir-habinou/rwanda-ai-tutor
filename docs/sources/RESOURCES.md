# Source inventory — REB e-learning platform

All curriculum material is published free of charge by the **Rwanda Basic
Education Board (REB)** at `https://elearning.reb.rw`. Content is the property
of the Government of Rwanda; REB must be credited when the content is quoted.

Verified 2 December 2026. REB renames files periodically, so
`scripts/fetch_corpus.sh` resolves links from the folder pages at run time
rather than hard-coding file URLs.

---

## 1. Corpus actually used by this project

| Document | Link |
|---|---|
| Physics Senior 3 Student's Book 2026-2027 | `https://elearning.reb.rw/mod/folder/view.php?id=17482` |
| Physics Senior 2 Student's Book 2026-2027 | `https://elearning.reb.rw/mod/folder/view.php?id=17481` |
| Ordinary Level Physics Syllabus (REB, Kigali 2015) | `https://elearning.reb.rw/mod/resource/view.php?id=11028` |

## 2. Secondary textbooks, all subjects (17 per level)

| Level | Folder |
|---|---|
| Senior 1 | `https://elearning.reb.rw/mod/folder/view.php?id=17480` |
| Senior 2 | `https://elearning.reb.rw/mod/folder/view.php?id=17481` |
| Senior 3 | `https://elearning.reb.rw/mod/folder/view.php?id=17482` |
| Senior 4 | `https://elearning.reb.rw/mod/folder/view.php?id=17484` |

## 3. Syllabi (Competence-Based Curriculum)

| Resource | Link |
|---|---|
| Syllabus folder, all subjects and levels | `https://elearning.reb.rw/mod/folder/view.php?id=4733` |
| Ordinary Level Physics Syllabus | `https://elearning.reb.rw/mod/resource/view.php?id=11028` |
| Curriculum Framework, Pre-Primary to Upper Secondary (2015) | `https://elearning1.ur.ac.rw/mod/resource/view.php?id=176962` |
| REB institutional portal | `https://www.reb.gov.rw` |

## 4. Kinyarwanda-language material

**Finding: REB publishes science in English at every level.** The Senior 3 and
Senior 2 Physics books are English-only, and the Primary 1 *Science and
Elementary Technology* Pupil's Book (2025 revision) was checked and is also in
English. Kinyarwanda exists on the platform as a **school subject**, never as a
language of science instruction.

This is the gap the project addresses, and it is why the tutor retrieves in
English and explains in Kinyarwanda.

The Kinyarwanda subject books remain valuable to this project as an
**age-graded register reference**: authentic pedagogical Kinyarwanda written by
REB for learners of a known age.

| Resource | Link |
|---|---|
| Kinyarwanda S1 (Student's Book + Teacher's Guide) | `https://elearning.reb.rw/course/view.php?id=540` |
| Kinyarwanda S2 | `https://elearning.reb.rw/course/view.php?id=769` |
| Kinyarwanda S4 | `https://elearning.reb.rw/course/view.php?id=1261` |
| Kinyarwanda S5 | `https://elearning.reb.rw/course/view.php?id=1292` |
| Kinyarwanda Primary 4 / 5 / 6 | `.../course/view.php?id=1731` / `1733` / `1734` |
| Graded readers P1-P3 (USAID Tunoze Gusoma) | `https://elearning.reb.rw/course/view.php?id=1608` |
| Full course search | `https://elearning.reb.rw/course/search.php?search=Kinyarwanda` |

The Teacher's Guides matter most here: they contain *explanatory* Kinyarwanda —
how a teacher introduces and clarifies a concept — which is the exact register a
tutor needs.

## 5. Kinyarwanda NLP resources

| Resource | Content | Note |
|---|---|---|
| `mbazaNLP/Kinyarwanda_English_parallel_dataset` (Hugging Face) | ~55k RW-EN sentence pairs | large share of religious text; samples appear stop-word stripped — useful for vocabulary, weak for register |
| `umwe/wandaa-v06-dictionary` (Hugging Face) | word-level EN↔RW dictionary | term checking |
| `TabuLM-Research/KinyaEmbed` (Hugging Face) | Kinyarwanda sentence embeddings | only needed if indexing Kinyarwanda directly |
| Rwanda Academy of Language and Culture (RALC) | official language body, est. 2010 | terminology authority to cite |
| LORELEI Kinyarwanda Language Pack (LDC2022T01) | ~11.9M words monolingual, 3.4M parallel | licensed, not freely available |

Published Kinyarwanda NLP work notes that general multilingual encoders
(LaBSE, mE5, BGE-M3) nominally cover Kinyarwanda but under-represent it badly
in practice, producing poor Kinyarwanda embeddings. This is the documented
reason the retrieval layer operates in English.

## 6. Evaluation material

| Resource | Use |
|---|---|
| REB past national examination papers | source of realistic S3 Physics questions |
| Ordinary Level Physics Syllabus, key unit competences | curriculum alignment criterion in the rubric |
