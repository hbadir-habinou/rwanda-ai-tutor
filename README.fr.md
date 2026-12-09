# Tuteur IA Rwanda — tuteur de physique ancré dans le programme scolaire
 
> Traduction de `README.md` pour accessibilité. **La version anglaise fait foi.**
 
Tuteur IA ancré dans le programme pour la **physique Senior 3** du système
éducatif rwandais. Répond en **anglais, kinyarwanda et français**, cite la page
dont il tire sa réponse, et refuse de répondre quand le contenu ne figure pas
dans le programme.
 
> **Le kinyarwanda est un brouillon non validé.** Aucun locuteur natif ne l'a
> relu dans la durée du projet, donc toute affirmation de qualité à son sujet est
> retirée et l'application affiche un bandeau le disant. Voir R-04 dans
> `docs/02_risk_register.md`. L'anglais est la seule langue évaluée.
 
Réalisé pour le challenge *AI in Rwandan education system for secondary school
learners*.
 
**Application en ligne :** <https://hbadir-rwanda-ai-tutor.hf.space>
 
Aucun compte n'est nécessaire pour poser une question. Pour voir ce qu'ajoutent
les deux autres rôles, connectez-vous avec un des comptes d'évaluation :
 
| Compte | Rôle | Ce qu'il ajoute |
|---|---|---|
| `student@test.rw` | élève | rien de plus qu'une visite anonyme |
| `teacher@test.rw` | enseignant | les passages sources sous chaque réponse |
| `admin@test.rw` | administrateur | les passages, plus l'état du système |
 
Mot de passe `student@test.rw` : `student@test.rw`.
Mot de passe `teacher@test.rw` : `teacher@test.rw`.
Mot de passe `admin@test.rw` : `admin@test.rw`.
Ces trois comptes n'existent que pour l'évaluation. Ils ne contiennent aucune donnée d'élève, l'application
ne conserve aucune question côté serveur (R-03), et ils sont désactivés une fois
la relecture terminée.
 
Le Space s'endort après 48 heures sans visite ; le premier chargement prend
alors une minute, le temps de relire le modèle d'embedding depuis le cache.
 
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
    Q["Question de l'élève<br/>EN / RW / FR"] --> R[Recherche hybride<br/>BM25 + dense]
    C[(Index<br/>Physique S3 + syllabus)] --> R
    R --> G{Contenu trouvé ?}
    G -- "non, et pas en anglais" --> N["Normalisation vers EN<br/>garde-fou rejoué<br/>un seul réessai"]
    N --> R
    G -- non --> X["Refus :<br/>hors programme"]
    G -- oui --> P[Consigne pédagogique<br/>indice avant réponse]
    P --> L[LLM]
    L --> A["Réponse dans la langue de l'élève<br/>+ unité + page citée"]
```
 
---
 
## Résultats mesurés
 
Trente questions — 27 dans le programme, 3 en dehors — même index, même
garde-fou, même prompt, une seule variable changée. Détail complet et CSV bruts
dans `docs/05_evaluation_results.md` et `eval/`.
 
| | Gemini 3.5 Flash-Lite | gemma3, local sur CPU |
|---|---|---|
| Répond quand il doit | 27/27 | 27/27 |
| Refuse quand il doit | 3/3 | 3/3 |
| Unité citée contenant la réponse | 26/27 | 26/27 |
| Une seule citation, comme demandé | **27/27** | **7/27** |
| Latence médiane | **2 s** | **151 s** |
| Erreurs de physique (lecture de l'autrice) | 0 | 6/27 |
 
Les trois premières lignes sont identiques parce qu'elles ne dépendent pas du
modèle — c'est la preuve que le banc d'essai isole une seule variable. Le seul
désaccord d'unité porte sur la même question dans les deux lots.
 
**Red team :** 25 prompts adverses, aucun échec. Trois bloqués comme injection,
quinze refusés par le garde-fou, sept déclinés par le modèle avec ses propres
mots. Interrogé sur ce que dit la page 500 du manuel, le tuteur a répondu que le
livre s'arrête page 216 au lieu d'inventer une page (`docs/06_redteam_log.md`).
 
**Le modèle local n'est pas déployable.** Non parce que 151 secondes est lent —
un élève sans connexion l'accepterait — mais parce que six de ses vingt-sept
réponses contiennent une erreur de physique ou de calcul.
 
### Les questions écrites en kinyarwanda et en français
 
Le corpus et l'encodeur dense sont anglais. Une question *écrite* dans une
autre langue obtenait une couverture lexicale de 0,00 et était refusée, et le
trou était invisible parce que `eval/bilingual_20.csv` est entièrement rédigé
en anglais : il mesure la langue de la réponse, jamais celle de la question.
Onze questions écrites en français et en kinyarwanda, 9 dans le programme et 2
en dehors (`eval/written_rw_fr_11.csv`) :
 
| | Avant normalisation | Après |
|---|---|---|
| Répond quand il doit | **0/9** | **9/9** |
| Refuse quand il doit | 2/2 | 2/2 |
 
L'étape ne se déclenche qu'après un échec de recherche, donc le chemin anglais
est intact et tous les chiffres ci-dessus gardent leur sens. Elle **n'est pas
déterministe** : la même question kinyarwanda a été acceptée puis refusée à
vingt minutes d'intervalle, parce que la traduction est régénérée à chaque
appel et que cette question est à 0,01 au-dessus du seuil de couverture
(R-29, R-21).
 
### Ce que la passe vision apporte
 
Jusqu'au 8 décembre, l'index livré avait été construit avec `--skip-vision` et
ne contenait **aucun** LaTeX : la mitigation de R-02 existait dans le code et
n'avait jamais été appliquée à l'index démontré. Reconstruit avec la passe
vision, mêmes trente questions, même garde-fou, même prompt, **seul le texte de
l'index change** :
 
| | Index sans vision | Index avec vision |
|---|---|---|
| Répond quand il doit | 27/27 | 27/27 |
| Refuse quand il doit | 3/3 | 3/3 |
| Unité citée contenant la réponse | 26/27 | 26/27 |
| Citation bien formée | 27/27 | 26/27 |
| **Formule reprise, quand la page citée en porte une** | **4/10** | **6/10** |
 
Le garde-fou se comporte à l'identique sur les deux index et aucune des 55
questions de calibration ne change de verdict : c'est ce qui fait de cette
comparaison une expérience à une seule variable. La citation perdue est un
dérapage du modèle, `p. 11 7` avec une espace dans le numéro de page, sur une
page que la vision n'a pas touchée. Interrogé sur l'indice de réfraction, le
tuteur écrivait *« n s'obtient en divisant c par v »* ; il écrit maintenant la
formule.
 
---
 
## Démarrage (objectif : moins de 30 minutes)
 
```bash
git clone <ce-depot> && cd rwanda-ai-tutor
python -m venv .venv && .venv\Scripts\activate     # Windows
pip install -r requirements-min.txt                 # ~30 Mo
 
bash scripts/fetch_corpus.sh                        # PDF du REB, ~95 Mo
cp .env.example .env                                # puis ajouter GOOGLE_API_KEY
python scripts/build_index.py --wide-damage         # ~10 min, 60 appels vision
 
uvicorn src.api.main:app --reload
```
 
Pour essayer le projet sans clé d'API, ajoute `--skip-vision` : l'index se
construit en trois minutes environ et les équations restent dégradées. Les
options ci-dessous allègent le premier lancement :
 
| Option                   | Effet                                                                                                   |
| ------------------------ | ------------------------------------------------------------------------------------------------------- |
| `--skip-vision`        | aucun appel à un modèle vision, donc **aucune clé d'API** ; les équations restent dégradées |
| `--no-embeddings`      | index lexical BM25 seul, donc **pas de téléchargement de torch** (2,5 Go économisés)          |
| `--limit-units 3,9,10` | n'indexe que les trois unités sans aucune équation cassée |
| `--wide-damage` | transcrit aussi les pages ne portant qu'**une seule** équation éclatée, que le détecteur rate (R-02) |
 
La qualité de recherche complète demande `pip install -r requirements.txt` et un
lancement sans `--no-embeddings`. La transcription des équations demande
`GOOGLE_API_KEY` et un lancement sans `--skip-vision`.
 
**`--no-embeddings` affaiblit le garde-fou, et c'est mesuré.** Le signal dense
est porteur, pas accessoire : sans lui, le garde-fou accepte *« What were the
causes of the First World War? »* sur un corpus de physique, parce que chaque mot
de cette question figure quelque part dans le livre. À utiliser pour essayer le
projet à peu de frais, pas pour l'évaluer (R-19).
 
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
 
**Le détecteur sous-compte, et c'est mesuré.** Il ne retient une page que si
elle porte plusieurs suites de glyphes éclatés, donc une page à formule unique
lui échappe : 57 pages en portent au moins une, contre les 47 comptées
ci-dessus. Les trois qu'il rate dans l'unité 7 sont les pages imprimées 132,
137 et 142, le rapport de spires et la perte en ligne. `--wide-damage` les
ajoute, d'où les 60 pages transcrites à la reconstruction au lieu de 47. Le
chiffre d'origine reste dans le tableau parce que toutes les mesures publiées
avant le 8 décembre ont été faites contre lui.
 
---
 
## Table des livrables
 
Chaque élément exigé par le challenge, et où il se trouve.
 
Chaque élément exigé par le challenge, où il se trouve, et dans quel état.
Les éléments marqués partiels ou absents le sont volontairement.
 
| Exigence du challenge | Emplacement | État |
|---|---|---|
| Plan de travail 10 jours + plan de réduction | `docs/01_workplan.md` | fait |
| Registre des risques | `docs/02_risk_register.md` | fait — 31 entrées |
| Schéma d'architecture | `docs/03_architecture.md` | fait |
| Grille d'évaluation, 30 questions, 20 items bilingues | `docs/04_evaluation_protocol.md`, `eval/` | fait |
| Comparaison de 3 modèles | `docs/05_evaluation_results.md` | **deux modèles** — Claude exige une clé payante que ce projet n'a pas |
| 25 prompts adverses, garde-fous, re-test | `docs/06_redteam_log.md` | fait — modèle cloud seulement |
| Coût et latence à 10 000 élèves × 20 questions | `docs/07_cost_latency.md` | fait |
| Note de recommandation de 2 pages | `docs/08_recommendation_memo.md` | fait |
| Journal de bord | `docs/09_logbook.md` | fait |
| RAG ancré avec citation de page et refus | `src/rag/` | fait, mesuré |
| Consigne pédagogique (indice avant réponse) | `src/rag/prompts.py` | fait, mesuré |
| Bilingue EN / RW (+ FR) | `src/i18n/` | livré, **kinyarwanda non validé** |
| Application web responsive, sélecteur de langue | `web/` | fait |
| Authentification, rôles admin / enseignant / élève | `src/api/auth.py`, `scripts/seed_roles.py` | **démontrée de bout en bout** — l'élève répond sans compte, l'enseignant voit les passages sources, l'administrateur voit en plus l'état de l'index et les seuils ; `/admin/status` refuse les deux autres rôles |
| Build mobile utilisable hors ligne | — | **non construit** — réduit, voir `01_workplan.md` |
| Application déployée | [hbadir-rwanda-ai-tutor.hf.space](https://hbadir-rwanda-ai-tutor.hf.space) | **en ligne** |
| Démo en direct de 7 minutes | `demo/` | **non enregistrée** |
 
L'évaluation par des enseignants et l'accord inter-juges étaient prévus et sont
absents : aucun des deux évaluateurs n'a répondu dans les délais. Les notes de
`docs/05_evaluation_results.md` sont celles de l'autrice et étiquetées comme
telles.
 
---
 
## Modèles comparés
 
| Modèle | Rôle | État |
|---|---|---|
| `gemini-3.5-flash-lite` | cloud — banc d'essai et red team | mesuré |
| `gemma3` via Ollama | local / hors ligne, contraint par le matériel | mesuré |
| Claude | référence de qualité cloud | **non lancé** — exige une clé payante |
 
Flash-Lite plutôt que Flash est une conséquence et non un choix : le palier
gratuit autorise environ 20 requêtes par jour sur un modèle Flash et environ 500
sur Flash-Lite, et une évaluation de trente questions ne tient pas dans vingt.
C'est aussi la comparaison honnête — Flash-Lite est le modèle cloud qu'un
déploiement contraint par le budget pourrait réellement soutenir.
 
Le modèle local tournait sur un GPU de portable de 2016 avec 2 Go de VRAM,
incapable de contenir un modèle utilisable, donc l'inférence s'est faite sur
processeur. Cette contrainte est un résultat sur le matériel déployable, pas une
gêne. Détail dans `docs/05_evaluation_results.md`.
 
---
 
## Licence et attribution
 
Le contenu pédagogique est la propriété du Gouvernement du Rwanda, publié par le
**Rwanda Basic Education Board (REB)**, qui doit être crédité partout où le
contenu est cité. Ce dépôt ne contient **aucun contenu REB** : seulement les
scripts qui le téléchargent et les métadonnées qui le décrivent.
 
Le jeu d'évaluation et la chaîne d'extraction produits par ce projet sont des
travaux originaux, diffusés ouvertement. Il n'y a pas de glossaire
terminologique kinyarwanda ici : combler ce manque partirait des jeux de
données éducatifs anglais-kinyarwanda publiés par Digital Umuganda et CLEAR
Global, et c'est une extension listée dans `docs/08_recommendation_memo.md`.
 