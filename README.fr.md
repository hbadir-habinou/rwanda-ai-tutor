# Tuteur IA Rwanda — tuteur de physique ancré dans le programme scolaire

> Traduction de `README.md` pour accessibilité. **La version anglaise fait foi.**

Tuteur IA ancré dans le programme pour la **physique Senior 3** du système
éducatif rwandais. Répond en **anglais, kinyarwanda et français**, cite la page
dont il tire sa réponse, et refuse de répondre quand le contenu ne figure pas
dans le programme.

Réalisé pour le challenge *AI in Rwandan education system for secondary school
learners*.

---

## Pourquoi cette architecture

Les sciences du secondaire rwandais sont publiées **en anglais uniquement** —
vérifié sur la plateforme e-learning du REB, y compris pour les sciences du
primaire (voir `docs/sources/RESOURCES.md`). Le kinyarwanda n'apparaît que
comme *matière*, jamais comme langue d'enseignement scientifique.

Le tuteur **cherche en anglais et explique dans la langue de l'élève**. Ce
n'est pas un contournement : c'est exactement le scénario décrit par la note de
concept du projet — un élève rencontre du contenu en anglais et a besoin de
l'explication en kinyarwanda.

```mermaid
flowchart LR
    Q["Question de l'élève<br/>EN / RW / FR"] --> N[Normalisation vers EN]
    N --> R[Recherche hybride<br/>BM25 + dense]
    C[(Index<br/>Physique S3 + syllabus)] --> R
    R --> G{Contenu trouvé ?}
    G -- non --> X["Refus :<br/>hors programme"]
    G -- oui --> P[Consigne pédagogique<br/>indice avant réponse]
    P --> L[LLM]
    L --> A["Réponse dans la langue de l'élève<br/>+ unité + page citée"]
```

---

## Démarrage (objectif : moins de 30 minutes)

```bash
git clone <ce-depot> && cd rwanda-ai-tutor
python -m venv .venv && .venv\Scripts\activate     # Windows
pip install -r requirements-min.txt                 # ~30 Mo

bash scripts/fetch_corpus.sh                        # PDF du REB, ~95 Mo
python scripts/build_index.py --skip-vision --no-embeddings

cp .env.example .env                                # puis ajouter les clés
uvicorn src.api.main:app --reload
```

Trois options rendent le premier lancement léger :

| Option                   | Effet                                                                                                   |
| ------------------------ | ------------------------------------------------------------------------------------------------------- |
| `--skip-vision`        | aucun appel à un modèle vision, donc **aucune clé d'API** ; les équations restent dégradées |
| `--no-embeddings`      | index lexical BM25 seul, donc **pas de téléchargement de torch** (2,5 Go économisés)          |
| `--limit-units 3,9,10` | n'indexe que les trois unités sans aucune équation cassée                                            |

La qualité de recherche complète demande `pip install -r requirements.txt` et un
lancement sans `--no-embeddings`. La transcription des équations demande
`GOOGLE_API_KEY` et un lancement sans `--skip-vision`.

**Crée toujours un environnement virtuel neuf pour ce projet.** Installer dans
l'environnement d'un autre projet provoque des conflits de dépendances.

---

## Corpus

Trois documents du REB, tous en PDF texte, téléchargés par
`scripts/fetch_corpus.sh`. Les PDF **ne sont pas committés** (volume, et le REB
détient les droits).

| Document                                    | Pages | Rôle                                   |
| ------------------------------------------- | ----- | --------------------------------------- |
| Physics Senior 3 Student's Book 2026-2027   | 223   | corpus principal — 10 unités          |
| Ordinary Level Physics Syllabus (REB, 2015) | 104   | référentiel d'alignement curriculaire |
| Physics Senior 2 Student's Book 2026-2027   | 213   | prérequis et remédiation              |

Provenance complète, URL et licence : `docs/sources/MANIFEST.csv` et
`docs/sources/RESOURCES.md`.

### Le problème des équations

Les PDF ont une couche texte, mais elle **détruit les équations**. `x² + 12x + 36`
ressort en glyphes séparés, un par ligne, dans le désordre. Mesure sur les 223
pages du manuel de Physique S3 :

| Unité | Titre                                           | Pages         | Passage vision nécessaire |
| ------ | ----------------------------------------------- | ------------- | -------------------------- |
| 1      | Uniform circular motion                         | 16            | 7 (44 %)                   |
| 2      | Linear momentum, impulse and collisions         | 20            | 10 (50 %)                  |
| 3      | Renewable and non-renewable energy sources      | 16            | **0**                |
| 4      | Quantity of heat and heat transfer              | 24            | 8 (33 %)                   |
| 5      | Atmospheric pressure and Archimedes' principles | 19            | 4 (21 %)                   |
| 6      | Basic electrical wiring and installation        | 29            | 9 (31 %)                   |
| 7      | Electrical power transmission                   | 18            | 3 (17 %)                   |
| 8      | Refraction of light                             | 31            | 6 (19 %)                   |
| 9      | Telecommunication channels                      | 20            | **0**                |
| 10     | Basic electronic components                     | 24            | **0**                |
|        | **Total**                                 | **223** | **47 (21 %)**        |

Les unités 3, 9 et 10 sont en prose pure et s'indexent parfaitement sans aucun
traitement. C'est ce qui détermine l'ordre de réduction dans
`docs/01_workplan.md`.

---

## Table des livrables

Chaque élément exigé par le challenge, et où il se trouve.

| Exigence du challenge                                          | Emplacement                                             |
| -------------------------------------------------------------- | ------------------------------------------------------- |
| Plan de travail sur 10 jours + plan de réduction              | `docs/01_workplan.md`                                 |
| Registre des risques (vie privée, biais, dépendance, triche) | `docs/02_risk_register.md`                            |
| Schéma d'architecture                                         | `docs/03_architecture.md`                             |
| Grille d'évaluation, 30 questions, 20 items bilingues         | `docs/04_evaluation_protocol.md`, `eval/`           |
| Comparaison de 3 modèles (qualité, langue, latence, coût)   | `docs/05_evaluation_results.md`                       |
| 25 prompts adverses, garde-fous, re-test                       | `docs/06_redteam_log.md`, `eval/adversarial_25.csv` |
| Coût et latence à 10 000 élèves × 20 questions            | `docs/07_cost_latency.md`                             |
| Note de recommandation de 2 pages                              | `docs/08_recommendation_memo.md` (+ PDF)              |
| Journal de bord                                                | `docs/09_logbook.md`                                  |
| RAG ancré avec citation de page et refus                      | `src/rag/`                                            |
| Consigne pédagogique (indice avant réponse)                  | `src/rag/prompts.py`                                  |
| Bilingue EN / RW (+ FR)                                        | `src/i18n/`                                           |
| Application web responsive, sélecteur de langue               | `web/`                                                |
| Authentification forte, rôles admin / enseignant / élève    | `src/api/auth.py`                                     |
| Build mobile utilisable hors ligne                             | `web/` (PWA installable)                              |
| Application et dépôt déployés                              | Hugging Face Space + ce dépôt                         |
| Démo en direct de 7 minutes                                   | `demo/`                                               |

---

## Modèles comparés

| Modèle                   | Rôle                                                  | Accès     |
| ------------------------- | ------------------------------------------------------ | ---------- |
| Gemini                    | cloud, palier gratuit — développement + banc d'essai | clé d'API |
| Claude                    | cloud, référence de qualité                         | clé d'API |
| Modèle ouvert via Ollama | local / hors ligne, contraint par le matériel         | aucun      |

Le matériel utilisé pour le modèle local et l'écart de qualité mesuré sont
reportés dans `docs/05_evaluation_results.md`.

---

## Licence et attribution

Le contenu pédagogique est la propriété du Gouvernement du Rwanda, publié par le
**Rwanda Basic Education Board (REB)**, qui doit être crédité partout où le
contenu est cité. Ce dépôt ne contient **aucun contenu REB** : seulement les
scripts qui le téléchargent et les métadonnées qui le décrivent.

Le jeu d'évaluation, la chaîne d'extraction et le glossaire terminologique
produits par ce projet sont des travaux originaux, diffusés ouvertement.
