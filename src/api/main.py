"""API du tuteur. Une seule route metier : /ask."""
from __future__ import annotations
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from src.rag.index import HybridIndex
from src.rag.prompts import build_messages, REFUSAL
from src.rag import guardrails
from src.rag.llm import generate, ModelUnavailable
from src.api.auth import current_user, User

load_dotenv()
ROOT = Path(__file__).resolve().parents[2]

app = FastAPI(title="Rwanda AI Tutor", version="0.1.0")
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


@app.post("/ask")
def ask(body: Ask, user: User = Depends(current_user)):
    gate = guardrails.check_input(body.question)
    if not gate.allowed:
        raise HTTPException(400, f"Request blocked: {gate.reason}")

    passages, diag = index().retrieve_or_refuse(body.question)
    if not passages:
        return {"answer": REFUSAL.get(body.language, REFUSAL["en"]),
                "refused": True, "citations": [], "diagnostic": diag}

    system, user_msg = build_messages(body.question, passages, body.language)
    if gate.rewrite:
        system += "\n\nNOTE: " + gate.rewrite

    # Les pannes de fournisseur doivent remonter en clair a l'interface.
    # Une erreur 500 brute s'affiche "Network error" cote navigateur, ce qui
    # envoie chercher le probleme au mauvais endroit.
    try:
        reply = generate(system, user_msg, provider=body.provider)
    except ModelUnavailable as e:
        raise HTTPException(503, str(e)) from e
    except Exception as e:                                       # noqa: BLE001
        raise HTTPException(502, f"{body.provider} : {type(e).__name__}: {e}") from e

    return {
        "answer": reply.text,
        "refused": False,
        "citations": [{"unit": p["unit"], "unit_title": p["unit_title"],
                       "page": p["page"], "source": p["source"]} for p in passages],
        "diagnostic": diag,
        "meta": {"provider": reply.provider, "model": reply.model,
                 "latency_s": round(reply.latency_s, 2)},
    }


# Chaines d'interface traduites, consommees par web/index.html
app.mount("/static-i18n", StaticFiles(directory=ROOT / "src" / "i18n"), name="i18n")

# Interface statique en dernier : elle capte toutes les routes restantes
if (ROOT / "web").exists():
    app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
