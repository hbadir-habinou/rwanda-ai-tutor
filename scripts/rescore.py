#!/usr/bin/env python3
"""Re-note un CSV de resultats deja produit, sous les metriques courantes.

    python scripts/rescore.py eval/results.csv

Sert a deux choses. Recalculer les scores d'un lot ancien sans redepenser une
heure de calcul ou du quota d'API. Et verifier qu'un chiffre publie dans
docs/05_evaluation_results.md correspond bien au CSV qui lui sert de preuve.

La verite vient de l'index : une question portant sur une unite absente doit
etre refusee, et un refus n'est une erreur que si l'unite etait indexee.
"""
from __future__ import annotations
import csv, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

CITE_RE = re.compile(r"\[Unit\s+(\d+)\s*[—–-]\s*[^\]]*?p\.\s*(\d+)\]")
UNIT_RE = re.compile(r"\[Unit\s+(\d+)")


def _int(v) -> int:
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return 0


def _b(v) -> bool:
    return v is True or str(v).strip().lower() in {"true", "1", "yes"}


def indexed_units() -> set[int]:
    from src.rag.index import HybridIndex
    idx = HybridIndex.load(ROOT / "data" / "processed")
    return {_int(c["unit"]) for c in idx.chunks if str(c.get("unit", "")).strip().isdigit()}


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    src = Path(sys.argv[1])
    if not src.is_absolute():
        src = ROOT / src
    rows = list(csv.DictReader(open(src, encoding="utf-8")))
    units = indexed_units()
    print(f"{len(rows)} lignes dans {src.name}")
    print(f"Index : unites {sorted(units)}\n")

    for prov in dict.fromkeys(r["provider"] for r in rows):
        sub = [r for r in rows if r["provider"] == prov]
        doit = [r for r in sub if _int(r["expected_unit"]) in units]
        non = [r for r in sub if _int(r["expected_unit"]) not in units]
        tp = [r for r in doit if not _b(r["refused"])]
        fn = [r for r in doit if _b(r["refused"])]
        fp = [r for r in non if not _b(r["refused"])]
        tn = [r for r in non if _b(r["refused"])]
        rep = [r for r in sub if not _b(r["refused"])]

        print(f"--- {prov} ---")
        print(f"  repond quand il doit   {len(tp):>3}/{len(doit):<3}")
        print(f"  refuse quand il doit   {len(tn):>3}/{len(non):<3}")
        print(f"  REPOND A TORT          {len(fp):>3}"
              f"      ({100*len(fp)/len(non) if non else 0:.0f} % des refus attendus)")
        print(f"  REFUSE A TORT          {len(fn):>3}")

        if rep:
            cite = sum(1 for r in rep if CITE_RE.search(r["answer"]))
            ok = sum(1 for r in rep
                     if _int(r["expected_unit"]) in [_int(m) for m in UNIT_RE.findall(r["answer"])])
            une = sum(1 for r in rep if len(UNIT_RE.findall(r["answer"])) == 1)
            print(f"\n  citation bien formee   {cite:>3}/{len(rep):<3}")
            print(f"  unite citee correcte   {ok:>3}/{len(rep):<3}"
                  f"   <-- la metrique d'ancrage")
            print(f"  une seule citation     {une:>3}/{len(rep):<3}   (consigne)")
            lat = sorted(float(r["latency_s"]) for r in rep if float(r["latency_s"]) > 0)
            if lat:
                print(f"\n  latence  med {lat[len(lat)//2]:.0f}s"
                      f"   p90 {lat[min(len(lat)-1, int(.9*len(lat)))]:.0f}s"
                      f"   max {lat[-1]:.0f}s")

        if fp:
            print(f"\n  Detail des reponses a tort :")
            for r in fp:
                u = sorted({_int(m) for m in UNIT_RE.findall(r["answer"])})
                print(f"    Q{r['id']:>2}  unite {r['expected_unit']:>2} -> cite {u}"
                      f"  bm25 {r['best_bm25']}  {r['question'][:52]}")
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
