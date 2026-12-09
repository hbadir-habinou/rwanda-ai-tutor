#!/usr/bin/env python3
"""Verifie la passe vision sur UNE page, avec l'erreur complete.

    python scripts/check_vision.py          # page PDF 135
    python scripts/check_vision.py 143

A lancer avant de depenser 47 appels : build_index.py attrape toutes les
exceptions pour ne pas interrompre un lot, ce qui est le bon comportement en
lot et le mauvais pour diagnostiquer.
"""
from __future__ import annotations
import os
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    print("python-dotenv absent : .env ne sera pas lu.")

PDF = ROOT / "data" / "raw" / "S3_Physics_SB.pdf"
PROMPT = ("Transcribe this textbook page into clean markdown. "
          "Render every equation in LaTeX between $ delimiters. "
          "Render tables as markdown tables. Keep headings. "
          "Output only the transcription, no commentary.")


def main() -> int:
    page = int(sys.argv[1]) if len(sys.argv) > 1 else 135
    cle = os.environ.get("GOOGLE_API_KEY")
    print(f"PDF            : {'present' if PDF.exists() else 'ABSENT'}  {PDF}")
    print(f"GOOGLE_API_KEY : {'presente (' + str(len(cle)) + ' caracteres)' if cle else 'ABSENTE'}")
    if not cle:
        print("\nC'est la cause. Ajouter GOOGLE_API_KEY dans .env a la racine.")
        return 1
    from src.rag.llm import default_model
    modele = default_model("gemini")
    print(f"GEMINI_MODEL   : {os.environ.get('GEMINI_MODEL') or '(non defini)'}")
    print(f"modele utilise : {modele}")

    print(f"\n1. Rendu de la page PDF {page} en PNG")
    try:
        from src.ingest.extract import render_page_png
        png = render_page_png(PDF, page, dpi=200)
        print(f"   ok, {len(png)} octets")
    except Exception:
        print("   ECHEC :")
        traceback.print_exc()
        return 1

    print("\n2. Appel vision")
    try:
        import google.generativeai as genai
        genai.configure(api_key=cle, transport="rest")
        m = genai.GenerativeModel(modele)
        r = m.generate_content([PROMPT, {"mime_type": "image/png", "data": png}],
                               request_options={"timeout": 60})
    except Exception:
        print("   ECHEC a l'appel :")
        traceback.print_exc()
        return 1
    try:
        texte = r.text
    except Exception:
        # Une reponse bloquee n'a pas de .text : la raison est dans candidates.
        print("   La reponse n'a pas de texte. Raison :")
        print(f"   prompt_feedback = {getattr(r, 'prompt_feedback', None)}")
        for c in getattr(r, "candidates", []) or []:
            print(f"   finish_reason = {getattr(c, 'finish_reason', None)}")
        return 1
    print(f"   ok, {len(texte)} caracteres, {texte.count('$')} delimiteurs LaTeX")
    print("\n--- debut de la transcription ---")
    print(" ".join(texte.split())[:600])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
