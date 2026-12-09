"""Abstraction des trois fournisseurs compares en Phase 3.

Interface unique : generate(system, user) -> (texte, latence_s, tokens).
Permet de rejouer le meme banc d'essai sur Gemini, Claude et Ollama.
"""
from __future__ import annotations
import os, sys, time
from dataclasses import dataclass

# Charge .env ici, et non dans chaque point d'entree. src/api/main.py le faisait
# deja ; les scripts non, d'ou un KeyError GOOGLE_API_KEY au banc d'essai alors
# que la meme cle marchait dans l'API.
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


# Les fournisseurs retirent leurs modeles sans preavis : un nom code en dur
# casse l'application du jour au lendemain. Tout passe donc par .env, et
# scripts/list_models.py dit lesquels la cle peut reellement utiliser.
DEFAULTS = {
    "gemini": "gemini-3.5-flash-lite",
    "claude": "claude-sonnet-4-5",
    "ollama": "gemma2:2b",
}


# Parametres de generation locale, ecrits noir sur blanc. Sans eux, Ollama
# applique ses propres defauts ET ceux du Modelfile du modele : la fenetre de
# contexte et la longueur de reponse changent d'une version a l'autre, et les
# mesures cessent d'etre reproductibles sur une autre machine.
OLLAMA_NUM_CTX = int(os.environ.get("OLLAMA_NUM_CTX", "4096"))
OLLAMA_NUM_PREDICT = int(os.environ.get("OLLAMA_NUM_PREDICT", "768"))


def default_model(provider: str) -> str:
    return os.environ.get(f"{provider.upper()}_MODEL") or DEFAULTS[provider]


def _require_key(name: str) -> str:
    """Une cle absente doit le dire, pas lever un KeyError nu au milieu d'un lot."""
    v = os.environ.get(name)
    if not v:
        raise ProviderUnreachable(
            f"{name} absente de l'environnement. Verifier que .env la contient "
            f"et que .env est bien a la racine du projet.")
    return v


@dataclass
class Reply:
    text: str
    latency_s: float
    provider: str
    model: str
    in_tokens: int = 0
    out_tokens: int = 0


# Delai maximal d'un appel au fournisseur. Sans plafond, le client gRPC de
# Google peut rester bloque plusieurs minutes sur un reseau instable : l'eleve
# attend devant un ecran vide sans savoir si le systeme travaille ou est mort.
# Mieux vaut echouer en une minute avec un message clair.
TIMEOUT_S = int(os.environ.get("LLM_TIMEOUT_S", "60"))


def _gemini(system: str, user: str, model: str | None = None) -> Reply:
    model = model or default_model("gemini")
    import google.generativeai as genai
    # transport REST plutot que gRPC : gRPC supporte mal les reseaux
    # instables, les proxys et les coupures DNS, et echoue en pendant.
    genai.configure(api_key=_require_key("GOOGLE_API_KEY"), transport="rest")
    m = genai.GenerativeModel(model, system_instruction=system)
    t0 = time.time()
    r = m.generate_content(user, request_options={"timeout": TIMEOUT_S})
    dt = time.time() - t0
    um = getattr(r, "usage_metadata", None)
    return Reply(r.text, dt, "gemini", model,
                 getattr(um, "prompt_token_count", 0) if um else 0,
                 getattr(um, "candidates_token_count", 0) if um else 0)


def _claude(system: str, user: str, model: str | None = None) -> Reply:
    model = model or default_model("claude")
    import anthropic
    c = anthropic.Anthropic(api_key=_require_key("ANTHROPIC_API_KEY"),
                            timeout=TIMEOUT_S)
    t0 = time.time()
    r = c.messages.create(model=model, max_tokens=1024, system=system,
                          messages=[{"role": "user", "content": user}])
    dt = time.time() - t0
    return Reply(r.content[0].text, dt, "claude", model,
                 r.usage.input_tokens, r.usage.output_tokens)


def _installed_ollama_model(host: str, wanted: str) -> str:
    """Renvoie `wanted` s'il est installe, sinon le premier modele disponible.

    Le nom configure et le nom reellement telecharge different souvent
    (gemma2:2b vs gemma3:latest). Echouer la-dessus alors qu'un modele
    utilisable est present sur la machine n'apporte rien.
    """
    import requests
    try:
        tags = requests.get(f"{host}/api/tags", timeout=5).json().get("models", [])
    except Exception:                                            # noqa: BLE001
        return wanted
    names = [m["name"] for m in tags]
    if not names or wanted in names:
        return wanted
    # correspondance sur la famille : "gemma2:2b" accepte "gemma3:latest"
    stem = wanted.split(":")[0].rstrip("0123456789")
    same = [n for n in names if n.split(":")[0].rstrip("0123456789") == stem]
    return (same or names)[0]


def _ollama(system: str, user: str, model: str | None = None) -> Reply:
    import requests
    model = model or default_model("ollama")
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    model = _installed_ollama_model(host, model)
    t0 = time.time()
    r = requests.post(f"{host}/api/chat", timeout=max(TIMEOUT_S, 300), json={
        "model": model, "stream": False,
        "options": {"num_ctx": OLLAMA_NUM_CTX,
                    "num_predict": OLLAMA_NUM_PREDICT,
                    "temperature": 0.2},
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}]})
    if r.status_code >= 400:
        # Ollama met la vraie cause dans le corps de la reponse : manque de
        # memoire, modele introuvable, contexte trop long. Un "500" nu
        # n'apprend rien ; le message, si.
        try:
            detail = r.json().get("error", r.text[:300])
        except Exception:                                        # noqa: BLE001
            detail = r.text[:300]
        raise RuntimeError(f"Ollama ({model}) : {detail}")
    d = r.json()
    itok = d.get("prompt_eval_count", 0)
    # Troncature silencieuse : quand le prompt remplit la fenetre, Ollama coupe
    # le debut du contexte - donc les passages, donc les citations - sans lever
    # d'erreur. La reponse parait normale et n'est plus ancree. On previent.
    if itok and itok > 0.85 * OLLAMA_NUM_CTX:
        print(f"\n  [alerte] prompt de {itok} tokens pour une fenetre de "
              f"{OLLAMA_NUM_CTX} : le contexte risque d'etre tronque",
              file=sys.stderr)
    return Reply(d["message"]["content"], time.time() - t0, "ollama", model,
                 itok, d.get("eval_count", 0))


PROVIDERS = {"gemini": _gemini, "claude": _claude, "ollama": _ollama}


class ModelUnavailable(RuntimeError):
    """Le modele demande n'existe plus ou la cle n'y a pas acces."""


class QuotaExhausted(RuntimeError):
    """Le palier gratuit du fournisseur est epuise."""


class ProviderUnreachable(RuntimeError):
    """Le fournisseur n'a pas repondu : reseau, DNS ou delai depasse."""


def generate(system: str, user: str, provider: str = "gemini", model: str | None = None) -> Reply:
    fn = PROVIDERS[provider]
    name = model or default_model(provider)
    try:
        return fn(system, user, name)
    except Exception as e:                                      # noqa: BLE001
        txt = str(e)
        low = txt.lower()
        if any(k in low for k in ("timeout", "deadline", "unavailable", "getaddrinfo",
                                  "connection", "resolve", "network")):
            raise ProviderUnreachable(
                f"{provider} n'a pas repondu en {TIMEOUT_S}s. Verifier la connexion "
                f"internet, puis reessayer. Detail : {type(e).__name__}"
            ) from e
        if "429" in txt or "quota" in low or "resource_exhausted" in low:
            # Le palier gratuit impose PLUSIEURS limites a la fois : par minute,
            # par jour, par modele et par cle. Mesure le 7 decembre : un modele
            # jamais appele s'est declare epuise des le premier appel, donc
            # changer de nom de modele ne donne pas forcement un quota neuf.
            # Seul le message de Google dit laquelle est touchee et quand elle
            # se relache : on le transmet au lieu de le remplacer par une
            # supposition.
            raise QuotaExhausted(
                f"Quota refuse par {provider} pour '{name}'.\n"
                f"  Message de {provider} : {txt[:400]}\n"
                f"  Y chercher le nom de la limite (PerMinute ou PerDay) et le "
                f"retry_delay.\n"
                f"  PerMinute : attendre une minute suffit.\n"
                f"  PerDay : attendre la reinitialisation ; changer de modele "
                f"ne la contourne pas toujours.\n"
                f"  Sans attendre : basculer sur le modele local (Ollama)."
            ) from e
        if "not found" in low or "404" in txt or "no longer available" in low:
            raise ModelUnavailable(
                f"Le modele '{name}' n'est pas disponible pour {provider}. "
                f"Lance : python scripts/list_models.py  puis mets le bon nom "
                f"dans .env ({provider.upper()}_MODEL=...)"
            ) from e
        raise
