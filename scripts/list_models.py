#!/usr/bin/env python3
"""Liste les modeles que ta cle peut reellement utiliser.

    python scripts/list_models.py

A lancer quand une requete echoue en 404 : les fournisseurs retirent leurs
modeles regulierement, et le nom valide d'hier ne l'est plus aujourd'hui.
Reporte le nom choisi dans .env, par exemple GEMINI_MODEL=gemini-3.8-flash
"""
from __future__ import annotations
import os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dotenv import load_dotenv                                   # noqa: E402
load_dotenv()

from src.rag.llm import DEFAULTS, default_model                  # noqa: E402


def gemini():
    key = os.environ.get("GOOGLE_API_KEY")
    if not key:
        print("  GOOGLE_API_KEY absente de .env")
        return
    import google.generativeai as genai
    genai.configure(api_key=key)
    names = []
    for m in genai.list_models():
        if "generateContent" in getattr(m, "supported_generation_methods", []):
            names.append(m.name.replace("models/", ""))
    if not names:
        print("  aucun modele de generation accessible")
        return
    for n in sorted(names):
        mark = "  <- defaut actuel" if n == default_model("gemini") else ""
        print(f"  {n}{mark}")


def ollama():
    import requests
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    try:
        r = requests.get(f"{host}/api/tags", timeout=5)
        r.raise_for_status()
    except Exception as e:                                        # noqa: BLE001
        print(f"  Ollama injoignable sur {host} ({type(e).__name__})")
        return
    tags = r.json().get("models", [])
    if not tags:
        print("  aucun modele telecharge. Essayer : ollama pull gemma2:2b")
        return
    for m in tags:
        size = m.get("size", 0) / 1e9
        print(f"  {m['name']:<28}{size:.1f} Go")


def anthropic_note():
    if os.environ.get("ANTHROPIC_API_KEY"):
        print(f"  cle presente ; defaut {default_model('claude')}")
        print("  liste des modeles : https://docs.claude.com/en/docs/about-claude/models")
    else:
        print("  ANTHROPIC_API_KEY absente de .env")


def main() -> int:
    print("Defauts configures :")
    for p in DEFAULTS:
        print(f"  {p:<9}{default_model(p)}")
    for title, fn in (("GEMINI", gemini), ("OLLAMA", ollama), ("CLAUDE", anthropic_note)):
        print(f"\n=== {title} ===")
        try:
            fn()
        except Exception as e:                                    # noqa: BLE001
            print(f"  erreur : {type(e).__name__}: {e}")
    print("\nPour changer un modele, ajouter dans .env :")
    print("  GEMINI_MODEL=...   CLAUDE_MODEL=...   OLLAMA_MODEL=...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
