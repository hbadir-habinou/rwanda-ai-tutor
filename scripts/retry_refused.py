#!/usr/bin/env python3
"""Retire d'un CSV de resultats les lignes refusees, pour qu'une reprise les rejoue.

    python scripts/retry_refused.py eval/bilingual_gemini.csv

Un refus est une decision du garde-fou, pas du modele. Des que les seuils, la
tokenisation ou le corpus changent, les refus enregistres ne disent plus rien
du systeme actuel - mais run_eval.py les considere comme faits et les saute.
Ce script les enleve, en gardant les reponses deja payees en quota.

Ecrit une sauvegarde .bak a cote avant de modifier quoi que ce soit.
"""
from __future__ import annotations
import csv, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    src = Path(sys.argv[1])
    if not src.is_absolute():
        src = ROOT / src
    if not src.exists():
        print(f"{src} introuvable")
        return 1

    rows = list(csv.DictReader(open(src, encoding="utf-8")))
    if not rows:
        print("fichier vide")
        return 1

    garde = [r for r in rows if r.get("outcome") != "refusal"]
    retires = len(rows) - len(garde)
    if not retires:
        print("aucun refus a retirer")
        return 0
    if not garde:
        print("toutes les lignes sont des refus : supprimer le fichier et "
              "relancer, ou utiliser --fresh")
        return 1

    sauvegarde = src.with_suffix(src.suffix + ".bak")
    shutil.copy2(src, sauvegarde)
    with open(src, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(garde)

    print(f"sauvegarde : {sauvegarde.name}")
    print(f"{retires} refus retires, {len(garde)} reponses conservees")
    print(f"Relancer la meme commande run_eval : elle rejouera les {retires} "
          f"questions et gardera les {len(garde)} deja payees.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
