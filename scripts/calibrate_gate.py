#!/usr/bin/env python3
"""Calibre le garde-fou de refus sur des mesures, au lieu de seuils devines.

    python scripts/calibrate_gate.py
    python scripts/calibrate_gate.py --set eval/questions_30.csv

Mesure les trois signaux (couverture lexicale, meilleur BM25, meilleur score
dense) sur chaque question, puis rejoue les seuils hors ligne et cherche une
zone sans erreur. Produit le tableau a reporter dans
docs/04_evaluation_protocol.md : un seuil publie doit venir d'une mesure.

Aucun appel de modele de langue : seule la recuperation tourne.
"""
from __future__ import annotations
import argparse, csv, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
# Empeche tout appel reseau cache du cote de huggingface pendant la mesure.
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="eval/questions_30.csv")
    ap.add_argument("--out", default="eval/gate_calibration.csv")
    args = ap.parse_args()

    from src.rag.index import HybridIndex
    idx = HybridIndex.load(ROOT / "data" / "processed")
    units = sorted({int(str(c["unit"]).strip()) for c in idx.chunks
                    if str(c.get("unit", "")).strip().isdigit()})
    rows = list(csv.DictReader(open(ROOT / args.set, encoding="utf-8")))
    print(f"Index : {len(idx.chunks)} morceaux, unites {units}")
    print(f"Dense : {'oui' if idx.embeddings is not None else 'NON (BM25 seul)'}")
    print(f"{len(rows)} questions\n")

    mes = []
    for i, q in enumerate(rows, 1):
        _, d = idx.search(q["question"], k=5)
        mes.append({
            "id": q.get("id", i), "expected_unit": int(q.get("expected_unit") or 0),
            "question": q["question"], "coverage": round(d["coverage"], 3),
            "best_bm25": round(d["best_bm25"], 3),
            "best_dense": round(d.get("best_dense") or 0.0, 3),
            "unknown_terms": "|".join(d.get("unknown_terms") or []),
        })
        print(f"  {i}/{len(rows)}", end="\r")
    print()

    dest = ROOT / args.out
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(mes[0].keys()))
        w.writeheader(); w.writerows(mes)
    print(f"Mesures brutes dans {dest}\n")

    # La verite vient de l'index : une unite absente doit etre refusee.
    dedans = [m for m in mes if m["expected_unit"] in units]
    dehors = [m for m in mes if m["expected_unit"] not in units]
    print(f"{len(dedans)} questions a accepter, {len(dehors)} a refuser")

    def erreurs(cov, lex, dense, mode):
        """mode 'ou' = regle actuelle ; 'et' = le dense devient bloquant."""
        def passe(m):
            score = ((m["best_bm25"] >= lex) or (m["best_dense"] >= dense)
                     if mode == "ou" else
                     (m["best_bm25"] >= lex) and (m["best_dense"] >= dense))
            return m["coverage"] >= cov and score
        return (sum(1 for m in dedans if not passe(m)),
                sum(1 for m in dehors if passe(m)))

    for sig, label in ((("ou"), "REGLE ACTUELLE : bm25 OU dense"),
                       (("et"), "REGLE PROPOSEE : bm25 ET dense")):
        print(f"\n{'=' * 58}\n{label}\n{'=' * 58}")
        zero, best = [], None
        for c in [x / 100 for x in range(50, 101, 5)]:
            for lx in [x / 2 for x in range(0, 31)]:
                for dn in [x / 100 for x in range(0, 81, 5)]:
                    fr, fa = erreurs(c, lx, dn, sig)
                    if best is None or fr + fa < best[0]:
                        best = (fr + fa, c, lx, dn, fr, fa)
                    if fr + fa == 0:
                        zero.append((c, lx, dn))
        tot, c, lx, dn, fr, fa = best
        print(f"  meilleur reglage : couverture {c:.2f}  bm25 {lx:.1f}  dense {dn:.2f}")
        print(f"  erreurs : {fr} refus a tort + {fa} accepte a tort = {tot}")
        if zero:
            cs = sorted({z[0] for z in zero}); ds = sorted({z[2] for z in zero})
            print(f"  ZONE SANS ERREUR : couverture {min(cs):.2f}-{max(cs):.2f}, "
                  f"dense {min(ds):.2f}-{max(ds):.2f}  ({len(zero)} combinaisons)")
            print(f"  -> prendre le centre, pas le bord : MIN_COVERAGE = "
                  f"{(min(cs)+max(cs))/2:.2f}, MIN_DENSE = {(min(ds)+max(ds))/2:.2f}")
        else:
            print("  aucune zone sans erreur avec cette regle")

    print(f"\n{'=' * 58}\nMARGE ENTRE LES DEUX CLASSES\n{'=' * 58}")
    for nom, cle in (("couverture", "coverage"), ("bm25", "best_bm25"),
                     ("dense", "best_dense")):
        mn = min(m[cle] for m in dedans); mx = max(m[cle] for m in dehors)
        verdict = f"separable a partir de {mx:.3f}" if mn > mx else "SE CHEVAUCHENT"
        print(f"  {nom:<11} a accepter >= {mn:<8.3f} a refuser <= {mx:<8.3f} {verdict}")
    print("\n  Un seuil BM25 absolu ne se transporte pas d'un corpus a l'autre :")
    print("  il depend de la taille du corpus et de la frequence des termes.")
    print("  La couverture et le dense sont relatifs, donc transposables.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
