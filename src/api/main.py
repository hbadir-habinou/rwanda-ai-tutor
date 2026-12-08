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
from src.rag import guardrails
from src.rag.llm import (generate, ModelUnavailable, ProviderUnreachable,
                         QuotaExhausted)
from src.api.auth import current_user, require, User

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


@app.get("/me")
def me(user: User = Depends(current_user)):
    """Qui est connecte, et avec quel role. L'interface s'y adapte."""
    return {"uid": user.uid, "email": user.email, "role": user.role,
            "sees_passages": user.role in VOIT_LES_PASSAGES}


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
        raise HTTPException(400, f"Request blocked: {gate.reason}")

    t_ret = time.time()
    passages, diag = index().retrieve_or_refuse(body.question)
    retrieval_s = time.time() - t_ret

    if not passages:
        return {"answer": REFUSAL.get(body.language, REFUSAL["en"]),
                "refused": True, "citations": [], "diagnostic": diag,
                "meta": {"retrieval_s": round(retrieval_s, 3), "llm_s": 0.0}}

    system, user_msg = build_messages(body.question, passages, body.language)
    if gate.rewrite:
        system += "\n\nNOTE: " + gate.rewrite

    # Les pannes de fournisseur doivent remonter en clair a l'interface.
    # Une erreur 500 brute s'affiche "Network error" cote navigateur, ce qui
    # envoie chercher le probleme au mauvais endroit.
    try:
        reply = generate(system, user_msg, provider=body.provider)
    except QuotaExhausted as e:
        raise HTTPException(429, str(e)) from e
    except ModelUnavailable as e:
        print(f"[ask] modele indisponible : {e}")
        raise HTTPException(503, str(e)) from e
    except ProviderUnreachable as e:
        print(f"[ask] fournisseur injoignable : {e}")
        raise HTTPException(504, str(e)) from e
    except Exception as e:                                       # noqa: BLE001
        # Tracer cote serveur : sans cela, l'erreur ne part qu'au navigateur
        # et on ne peut pas diagnostiquer depuis le terminal.
        import traceback
        print(f"[ask] ECHEC {type(e).__name__}: {e}")
        traceback.print_exc()
        raise HTTPException(502, f"{body.provider} : {type(e).__name__}: {e}") from e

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
