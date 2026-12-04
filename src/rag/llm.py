"""Abstraction des trois fournisseurs compares en Phase 3.

Interface unique : generate(system, user) -> (texte, latence_s, tokens).
Permet de rejouer le meme banc d'essai sur Gemini, Claude et Ollama.
"""
from __future__ import annotations
import os, time
from dataclasses import dataclass


# Les fournisseurs retirent leurs modeles sans preavis : un nom code en dur
# casse l'application du jour au lendemain. Tout passe donc par .env, et
# scripts/list_models.py dit lesquels la cle peut reellement utiliser.
DEFAULTS = {
    "gemini": "gemini-3.8-flash",
    "claude": "claude-sonnet-4-5",
    "ollama": "gemma2:2b",
}


def default_model(provider: str) -> str:
    return os.environ.get(f"{provider.upper()}_MODEL") or DEFAULTS[provider]


@dataclass
class Reply:
    text: str
    latency_s: float
    provider: str
    model: str
    in_tokens: int = 0
    out_tokens: int = 0


def _gemini(system: str, user: str, model: str | None = None) -> Reply:
    model = model or default_model("gemini")
    import google.generativeai as genai
    genai.configure(api_key=os.environ["GOOGLE_API_KEY"])
    m = genai.GenerativeModel(model, system_instruction=system)
    t0 = time.time()
    r = m.generate_content(user)
    dt = time.time() - t0
    um = getattr(r, "usage_metadata", None)
    return Reply(r.text, dt, "gemini", model,
                 getattr(um, "prompt_token_count", 0) if um else 0,
                 getattr(um, "candidates_token_count", 0) if um else 0)


def _claude(system: str, user: str, model: str | None = None) -> Reply:
    model = model or default_model("claude")
    import anthropic
    c = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    t0 = time.time()
    r = c.messages.create(model=model, max_tokens=1024, system=system,
                          messages=[{"role": "user", "content": user}])
    dt = time.time() - t0
    return Reply(r.content[0].text, dt, "claude", model,
                 r.usage.input_tokens, r.usage.output_tokens)


def _ollama(system: str, user: str, model: str | None = None) -> Reply:
    import requests
    model = model or default_model("ollama")
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    t0 = time.time()
    r = requests.post(f"{host}/api/chat", timeout=600, json={
        "model": model, "stream": False,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}]})
    r.raise_for_status()
    d = r.json()
    return Reply(d["message"]["content"], time.time() - t0, "ollama", model,
                 d.get("prompt_eval_count", 0), d.get("eval_count", 0))


PROVIDERS = {"gemini": _gemini, "claude": _claude, "ollama": _ollama}


class ModelUnavailable(RuntimeError):
    """Le modele demande n'existe plus ou la cle n'y a pas acces."""


def generate(system: str, user: str, provider: str = "gemini", model: str | None = None) -> Reply:
    fn = PROVIDERS[provider]
    name = model or default_model(provider)
    try:
        return fn(system, user, name)
    except Exception as e:                                      # noqa: BLE001
        txt = str(e)
        if "not found" in txt.lower() or "404" in txt or "no longer available" in txt.lower():
            raise ModelUnavailable(
                f"Le modele '{name}' n'est pas disponible pour {provider}. "
                f"Lance : python scripts/list_models.py  puis mets le bon nom "
                f"dans .env ({provider.upper()}_MODEL=...)"
            ) from e
        raise
