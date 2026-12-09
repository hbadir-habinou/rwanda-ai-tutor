#!/usr/bin/env python3
"""Pourquoi cette question est-elle acceptee ou refusee ?

    python scripts/check_gate.py "Why does a car skid on a bend?"
    python scripts/check_gate.py "Kuki imodoka iteterera mu mapfundo?" --language rw

Affiche les trois signaux du garde-fou et dit lequel bloque. Quand la
recherche directe echoue, la question est traduite comme le fait /ask, et les
signaux sont recalcules sur la traduction : c'est le seul moyen de voir ce que
la porte a reellement juge.

Un appel de modele seulement, et uniquement si la traduction se declenche.
"""
from __future__ import annotations
import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")


def rapport(idx, question: str, titre: str) -> bool:
    _, d = idx.search(question, k=5)
    seuils = (("couverture", d["coverage"], idx.MIN_COVERAGE),
              ("bm25", d["best_bm25"], idx.MIN_BM25),
              ("dense", d["best_dense"], idx.MIN_DENSE))
    print(f"\n{titre}\n  {question}")
    for nom, valeur, seuil in seuils:
        marge = valeur - seuil
        etat = "ok" if marge >= 0 else "BLOQUE"
        alerte = "   <-- marge sous 0.02" if 0 <= marge < 0.02 else ""
        print(f"    {nom:<11} {valeur:>8.3f}  seuil {seuil:<6} {etat}{alerte}")
    if d.get("unknown_terms"):
        print(f"    termes absents du corpus : {', '.join(d['unknown_terms'])}")
    print(f"    verdict : {'ACCEPTEE' if d['in_domain'] else 'REFUSEE'}")
    return d["in_domain"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("question")
    ap.add_argument("--language", default="en", choices=["en", "rw", "fr"])
    ap.add_argument("--provider", default="gemini")
    args = ap.parse_args()

    from src.rag.index import HybridIndex
    from src.rag.query import vers_anglais, semble_non_anglais
    idx = HybridIndex.load(ROOT / "data" / "processed")
    print(f"Index : {len(idx.chunks)} morceaux, dense "
          f"{'oui' if idx.embeddings is not None else 'NON'}")

    if rapport(idx, args.question, "Question telle qu'elle est posee"):
        return 0
    if args.language == "en" and not semble_non_anglais(args.question):
        print("\nTexte anglais : /ask ne traduirait pas. Refus definitif.")
        return 0

    print("\nLa recherche directe echoue : /ask traduit et reessaie.")
    texte, ok = vers_anglais(args.question, provider=args.provider)
    if not ok:
        print("  traduction impossible")
        return 1
    rapport(idx, texte, "Traduction utilisee pour la recherche")
    print("\nLa traduction est regeneree a chaque appel et n'est pas\n"
          "deterministe : une question dont la marge est mince peut basculer\n"
          "d'une execution a l'autre.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
