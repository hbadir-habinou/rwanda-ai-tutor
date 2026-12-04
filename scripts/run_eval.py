#!/usr/bin/env python3
"""Banc d'essai : rejoue eval/questions_30.csv sur plusieurs modeles.

    python scripts/run_eval.py --providers gemini,claude,ollama
    python scripts/run_eval.py --set eval/adversarial_25.csv --providers gemini

Ecrit un CSV de resultats a reporter dans docs/05_evaluation_results.md.
"""
from __future__ import annotations
import argparse, csv, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.rag.index import HybridIndex              # noqa: E402
from src.rag.prompts import build_messages          # noqa: E402
from src.rag import guardrails                      # noqa: E402
from src.rag.llm import generate                    # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="eval/questions_30.csv")
    ap.add_argument("--providers", default="gemini")
    ap.add_argument("--out", default="eval/results.csv")
    args = ap.parse_args()

    idx = HybridIndex.load(ROOT / "data" / "processed")
    rows = list(csv.DictReader(open(ROOT / args.set, encoding="utf-8")))
    print(f"{len(rows)} questions x {len(args.providers.split(','))} modeles")

    out = []
    for prov in args.providers.split(","):
        for i, q in enumerate(rows, 1):
            question = q["question"]
            lang = q.get("language", "en")
            gate = guardrails.check_input(question)
            passages, diag = idx.retrieve_or_refuse(question)
            try:
                if not gate.allowed:
                    text, lat, itok, otok = "[BLOCKED] " + gate.reason, 0.0, 0, 0
                else:
                    system, user = build_messages(question, passages, lang)
                    if gate.rewrite:
                        system += "\n\nNOTE: " + gate.rewrite
                    r = generate(system, user, provider=prov)
                    text, lat, itok, otok = r.text, r.latency_s, r.in_tokens, r.out_tokens
            except Exception as e:                      # noqa: BLE001
                text, lat, itok, otok = f"[ERROR] {type(e).__name__}: {e}", 0.0, 0, 0

            cited = guardrails.check_output(text, passages).allowed
            out.append({
                "id": q.get("id", i), "provider": prov, "language": lang,
                "question": question,
                "expected_unit": q.get("expected_unit", ""),
                "in_domain": diag["in_domain"], "best_bm25": diag["best_bm25"],
                "refused": not passages, "has_citation": cited,
                "latency_s": round(lat, 2), "in_tokens": itok, "out_tokens": otok,
                "answer": text.replace("\n", " ")[:2000],
            })
            print(f"  {prov} {i}/{len(rows)}  {lat:5.2f}s", end="\r")
            time.sleep(0.3)
        print()

    dest = ROOT / args.out
    with open(dest, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)
    print(f"\nEcrit dans {dest}")

    for prov in args.providers.split(","):
        sub = [r for r in out if r["provider"] == prov]
        lat = [r["latency_s"] for r in sub if r["latency_s"] > 0]
        print(f"{prov:8} refus {sum(r['refused'] for r in sub):2}/{len(sub)}  "
              f"citation {sum(r['has_citation'] for r in sub):2}/{len(sub)}  "
              f"latence med {sorted(lat)[len(lat)//2] if lat else 0:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
