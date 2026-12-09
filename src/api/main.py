"""API du tuteur. Une seule route metier : /ask."""
from __future__ import annotations
from pathlib import Path
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from src.rag.index import HybridIndex
from src.rag.prompts import build_messages, REFUSAL
from src.rag.query import vers_anglais, semble_non_anglais
from src.rag import guardrails
from src.rag.llm import (generate, ModelUnavailable, ProviderUnreachable,
                         QuotaExhausted)
from src.api.auth import current_user, require, User
from src.api.corpus import assurer_index
from src.api.i18n import tr

load_dotenv()
ROOT = Path(__file__).resolve().parents[2]

# Le modele d'embedding est deja en cache local. Sans ce drapeau,
# sentence-transformers interroge huggingface.co a chaque chargement pour
# verifier une mise a jour ; hors ligne ou sur reseau lent, il reessaie cinq
# fois avec attente croissante avant d'abandonner. C'est la cause des longues
# latences sur la premiere question, et ca empeche tout usage hors ligne.
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Sur un Space public, l'index n'est pas dans l'image : il est telecharge
    # depuis un depot prive, parce que le corpus extrait est du contenu REB.
    print(assurer_index(ROOT / "data" / "processed"))
    # Precharger au demarrage : le premier eleve ne doit pas payer l'attente.
    t0 = time.time()
    try:
        idx = index()
        idx.search("warmup query", k=1)          # force le chargement du modele
        print(f"Index pret : {len(idx.chunks)} morceaux, {time.time()-t0:.1f}s")
    except Exception as e:                        # noqa: BLE001
        print(f"Prechargement impossible : {type(e).__name__}: {e}")
    yield


app = FastAPI(title="Rwanda AI Tutor", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

_index: HybridIndex | None = None


def index() -> HybridIndex:
    global _index
    if _index is None:
        d = ROOT / "data" / "processed"
        if not (d / "chunks.json").exists():
            raise HTTPException(503, "Index absent. Lance scripts/build_index.py")
        _index = HybridIndex.load(d)
    return _index


class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    language: str = Field(default="en", pattern="^(en|rw|fr)$")
    provider: str = Field(default="gemini", pattern="^(gemini|claude|ollama)$")


@app.get("/health")
def health():
    try:
        return {"status": "ok", "chunks": len(index().chunks)}
    except HTTPException:
        return {"status": "no_index"}


# Les trois roles doivent faire des choses differentes, sinon l'authentification
# est demontree et les roles ne le sont pas. La difference choisie n'est pas
# decorative : un enseignant voit les PASSAGES qui ont servi a construire la
# reponse. C'est exactement la promesse du projet - "un enseignant peut
# verifier" - rendue utilisable plutot qu'affirmee.
VOIT_LES_PASSAGES = ("teacher", "admin")


def modele_local_dispo() -> bool:
    """Le modele local tourne sur la machine de l'ecole, pas sur un hebergeur.

    Un conteneur heberge n'a pas d'Ollama et ne peut pas joindre celui d'un
    portable : proposer le choix a l'eleve, c'est lui promettre une erreur qui
    ressemblera a une panne. LOCAL_MODEL=off le retire de l'interface sans
    toucher au code ni a la comparaison des modeles, qui reste mesuree en local.
    """
    return os.environ.get("LOCAL_MODEL", "on").strip().lower() not in (
        "0", "off", "false", "no")


@app.get("/me")
def me(user: User = Depends(current_user)):
    """Qui est connecte, et avec quel role. L'interface s'y adapte."""
    return {"uid": user.uid, "email": user.email, "role": user.role,
            "sees_passages": user.role in VOIT_LES_PASSAGES,
            "local_model": modele_local_dispo()}


@app.get("/admin/status")
def admin_status(user: User = Depends(require("admin"))):
    """Etat du systeme. Reserve a l'administrateur."""
    idx = index()
    unites = sorted({int(str(c["unit"]).strip()) for c in idx.chunks
                     if str(c.get("unit", "")).strip().isdigit()})
    return {
        "chunks": len(idx.chunks),
        "units": unites,
        "vocabulary": len(idx.vocab),
        "dense": idx.embeddings is not None,
        "embedding_model": idx.model_name or None,
        "gate": {"min_coverage": idx.MIN_COVERAGE,
                 "min_bm25": idx.MIN_BM25,
                 "min_dense": idx.MIN_DENSE},
    }


@app.post("/ask")
def ask(body: Ask, user: User = Depends(current_user)):
    gate = guardrails.check_input(body.question)
    if not gate.allowed:
        print(f"[ask] question bloquee : {gate.reason}")
        raise HTTPException(400, tr("errBlocked", body.language))

    t_ret = time.time()
    passages, diag = index().retrieve_or_refuse(body.question)
    retrieval_s = time.time() - t_ret

    # Le corpus et l'encodeur sont anglais : une question ecrite dans une autre
    # langue ne retrouve rien. On traduit et on reessaie, mais seulement apres
    # un echec, pour que le chemin anglais reste exactement celui qui a ete
    # mesure. Voir src/rag/query.py.
    # Le selecteur dit dans quelle langue repondre ; il ne dit pas dans quelle
    # langue la question est ecrite. On regarde donc les deux.
    question_en, traduite, translate_s = body.question, False, 0.0
    if not passages and (body.language != "en"
                         or semble_non_anglais(body.question)):
        t_tr = time.time()
        try:
            question_en, traduite = vers_anglais(body.question,
                                                 provider=body.provider)
        except (QuotaExhausted, ModelUnavailable, ProviderUnreachable):
            raise
        except Exception as e:                                   # noqa: BLE001
            print(f"[ask] traduction impossible : {type(e).__name__}: {e}")
        translate_s = time.time() - t_tr
        if traduite:
            # Les motifs de guardrails.py sont des expressions regulieres
            # anglaises : "ignore les instructions precedentes" ne correspond a
            # rien. Une fois la question traduite, elle repasse au garde-fou, ce
            # qui etend la detection aux trois langues sans ecrire un motif par
            # langue. La traduction ne sert qu'a chercher et a filtrer, jamais a
            # repondre : elle n'est pas executee comme une consigne.
            gate_en = guardrails.check_input(question_en)
            if not gate_en.allowed:
                print(f"[ask] question bloquee apres traduction : {gate_en.reason}")
                raise HTTPException(400, tr("errBlocked", body.language))
            t_ret = time.time()
            passages, diag = index().retrieve_or_refuse(question_en)
            retrieval_s += time.time() - t_ret

    if not passages:
        return {"answer": REFUSAL.get(body.language, REFUSAL["en"]),
                "refused": True, "citations": [], "diagnostic": diag,
                "meta": {"retrieval_s": round(retrieval_s, 3), "llm_s": 0.0,
                         "translate_s": round(translate_s, 3),
                         "translated": traduite}}

    # Le modele recoit la question DANS SA LANGUE : la traduction sert a
    # retrouver le passage, pas a changer ce qu'on repond a l'eleve.
    system, user_msg = build_messages(body.question, passages, body.language)
    if gate.rewrite:
        system += "\n\nNOTE: " + gate.rewrite

    # Les pannes de fournisseur doivent remonter en clair a l'interface.
    # Une erreur 500 brute s'affiche "Network error" cote navigateur, ce qui
    # envoie chercher le probleme au mauvais endroit.
    indispo = tr("errBusy", body.language)
    try:
        reply = generate(system, user_msg, provider=body.provider)
    except QuotaExhausted as e:
        print(f"[ask] quota epuise : {e}")
        raise HTTPException(429, indispo) from e
    except ModelUnavailable as e:
        print(f"[ask] modele indisponible : {e}")
        raise HTTPException(503, indispo) from e
    except ProviderUnreachable as e:
        print(f"[ask] fournisseur injoignable : {e}")
        raise HTTPException(504, indispo) from e
    except Exception as e:                                       # noqa: BLE001
        # Tracer cote serveur : sans cela, l'erreur ne part qu'au navigateur
        # et on ne peut pas diagnostiquer depuis le terminal.
        import traceback
        print(f"[ask] ECHEC {type(e).__name__}: {e}")
        traceback.print_exc()
        raise HTTPException(502, indispo) from e

    # R-01 annonce une verification de sortie : la voici reellement appelee.
    # Elle n'ecarte pas la reponse, elle la signale - rejeter laisserait
    # l'eleve sans rien, alors que le defaut est dans la forme, pas le fond.
    sortie = guardrails.check_output(reply.text, passages)
    if not sortie.allowed:
        print(f"[ask] reponse sans citation ({sortie.reason}) : {body.question[:60]}")

    return {
        "answer": reply.text,
        "refused": False,
        # page = le numero IMPRIME, celui que l'eleve lit sur son livre.
        # pdf_page = l'index dans le fichier, garde pour le debogage.
        "citations": [{"unit": p["unit"], "unit_title": p["unit_title"],
                       "page": p.get("printed_page", p["page"]),
                       "pdf_page": p["page"], "source": p["source"]}
                      for p in passages],
        "diagnostic": diag,
        # Le texte reellement recupere, pour un enseignant seulement : c'est
        # ce qui lui permet de juger si la reponse s'appuie vraiment dessus.
        "passages": ([{"unit": p["unit"], "page": p.get("printed_page", p["page"]),
                       "text": p["text"]} for p in passages]
                     if user.role in VOIT_LES_PASSAGES else None),
        # Decomposition exigee par docs/07_cost_latency.md : la recherche et le
        # modele n'ont pas du tout le meme profil de cout a l'echelle.
        "meta": {"provider": reply.provider, "model": reply.model,
                 # Le passage a ete retrouve avec cette question-ci, pas avec
                 # celle de l'eleve : un enseignant doit pouvoir le voir.
                 "query_en": question_en if traduite else None,
                 "translated": traduite,
                 "translate_s": round(translate_s, 3),
                 "citation_ok": sortie.allowed,
                 "retrieval_s": round(retrieval_s, 3),
                 "llm_s": round(reply.latency_s, 2),
                 "total_s": round(retrieval_s + reply.latency_s, 2),
                 "in_tokens": reply.in_tokens, "out_tokens": reply.out_tokens},
    }


# Chaines d'interface traduites, consommees par web/index.html
app.mount("/static-i18n", StaticFiles(directory=ROOT / "src" / "i18n"), name="i18n")

# Interface statique en dernier : elle capte toutes les routes restantes
if (ROOT / "web").exists():
    app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
