#!/usr/bin/env python3
"""Banc d'essai : rejoue eval/questions_30.csv sur plusieurs modeles.

    python scripts/run_eval.py --providers gemini,claude,ollama
    python scripts/run_eval.py --set eval/adversarial_25.csv --providers gemini

Ecrit un CSV de resultats a reporter dans docs/05_evaluation_results.md.
"""
from __future__ import annotations
import argparse, csv, re, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.rag.index import HybridIndex              # noqa: E402
from src.rag.prompts import build_messages, REFUSAL  # noqa: E402
from src.rag import guardrails                      # noqa: E402
from src.rag.llm import generate, QuotaExhausted, ProviderUnreachable  # noqa: E402
from src.rag.query import vers_anglais                 # noqa: E402

# Une citation bien formee porte l'unite, son titre et la page imprimee.
CITE_RE = re.compile(r"\[Unit\s+(\d+)\s*[\u2014\u2013-]\s*[^\]]*?p\.\s*(\d+)\]")
# Toute mention d'unite, meme mal formee, pour reperer l'unite visee.
UNIT_RE = re.compile(r"\[Unit\s+(\d+)")

# Schema du CSV de resultats. Sert a refuser de completer un fichier ecrit par
# une version anterieure, dont les colonnes ne correspondent plus.
COLS = ["id", "provider", "language", "question", "expected_unit",
        "should_answer", "in_domain", "best_bm25", "refused", "outcome",
        "translated", "has_citation",
        "cited_units", "unit_ok", "n_citations", "latency_s", "in_tokens",
        "out_tokens", "answer"]


def _f_tokens(r) -> float:
    """Nombre de tokens d'entree d'une ligne : zero pour un refus, qui n'a
    coute aucun appel."""
    try:
        return float(r.get("in_tokens") or 0)
    except (TypeError, ValueError):
        return 0.0


def _save(dest: Path, rows: list[dict]) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="eval/questions_30.csv")
    ap.add_argument("--providers", default="gemini")
    ap.add_argument("--out", default="eval/results.csv")
    ap.add_argument("--limit", type=int, default=0,
                    help="ne traiter que les N premieres questions ; "
                         "a utiliser pour un test rapide avant le lot complet")
    ap.add_argument("--fresh", action="store_true",
                    help="repartir de zero au lieu de completer un fichier existant ; "
                         "refuse d'effacer des reponses deja payees sans --force")
    ap.add_argument("--force", action="store_true",
                    help="avec --fresh, autorise l'effacement de reponses existantes")
    ap.add_argument("--no-translate", action="store_true",
                    help="ne pas normaliser vers l'anglais une question non "
                         "anglaise dont la recherche a echoue ; sert a mesurer "
                         "le avant/apres de cette etape")
    ap.add_argument("--delay", type=float, default=0.3,
                    help="secondes d'attente entre deux questions. Les paliers "
                         "gratuits limitent les requetes PAR MINUTE : 5 secondes "
                         "tient sous 12 req/min, 6 sous 10. Defaut 0.3, trop "
                         "rapide pour un palier gratuit.")
    args = ap.parse_args()

    idx = HybridIndex.load(ROOT / "data" / "processed")
    # Unites reellement presentes dans l'index. Le jeu de questions couvre tout
    # le manuel : si l'index n'en contient qu'une partie, refuser une question
    # portant sur une unite absente est le BON comportement et ne doit pas etre
    # compte comme une erreur. La verite se deduit donc de l'index lui-meme, et
    # le banc d'essai reste juste quel que soit le perimetre indexe.
    indexed_units = {int(str(c["unit"]).strip()) for c in idx.chunks
                     if str(c.get("unit", "")).strip().isdigit()}
    print(f"Index : {len(idx.chunks)} morceaux, unites {sorted(indexed_units)}")
    rows = list(csv.DictReader(open(ROOT / args.set, encoding="utf-8")))
    if args.limit:
        rows = rows[:args.limit]
    dest = ROOT / args.out

    # --fresh efface le fichier. Sur un lot deja paye en quota d'API, c'est une
    # perte seche et irreversible : on l'annonce et on exige --force.
    if args.fresh and dest.exists():
        try:
            with open(dest, encoding="utf-8") as f:
                deja = [r for r in csv.DictReader(f)
                        if r.get("outcome") == "answer"
                        or (r.get("outcome") is None
                            and not str(r.get("answer", "")).startswith("[ERROR]"))]
        except Exception:                                        # noqa: BLE001
            deja = []
        if deja and not args.force:
            cout = sum(1 for r in deja if _f_tokens(r) > 0)
            print(f"{dest} contient deja {len(deja)} reponse(s), dont {cout} "
                  f"payee(s) en appels d'API.")
            print("  --fresh les effacerait definitivement.")
            print("  Pour reprendre et completer : relancer SANS --fresh.")
            print("  Pour effacer malgre tout    : ajouter --force.")
            return 1

    # Reprise. Le palier gratuit de Gemini plafonne a 20 requetes par jour et
    # par modele, alors qu'un jeu complet en demande trente. Sans reprise, le
    # 21e appel fait perdre les vingt precedents. On ecrit donc au fur et a
    # mesure et on saute ce qui est deja fait.
    done: set[tuple[str, str]] = set()
    out: list[dict] = []
    if dest.exists() and not args.fresh:
        with open(dest, encoding="utf-8") as f:
            head = csv.DictReader(f).fieldnames or []
        manquantes = [c for c in COLS if c not in head]
        if manquantes:
            # Le fichier vient d'une version anterieure du banc d'essai. Le
            # completer melangerait deux schemas : le resume compterait faux et
            # l'ecriture planterait. Mieux vaut le dire que produire un
            # tableau errone.
            print(f"{dest} date d'une version anterieure du banc d'essai.")
            print(f"  colonnes manquantes : {', '.join(manquantes)}")
            print(f"  relancer avec --fresh, ou --out eval/results_v2.csv")
            return 1
        with open(dest, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if not str(r.get("answer", "")).startswith("[ERROR]"):
                    done.add((r["provider"], str(r["id"])))
                    out.append(r)
        if done:
            print(f"Reprise : {len(done)} reponses deja enregistrees dans {args.out}")

    total = len(rows) * len(args.providers.split(","))
    print(f"{len(rows)} questions x {len(args.providers.split(','))} modeles "
          f"= {total} appels, {total - len(done)} restants")

    stopped = False
    for prov in args.providers.split(","):
        if stopped:
            break
        for i, q in enumerate(rows, 1):
            qid = str(q.get("id", i))
            if (prov, qid) in done:
                continue
            question = q["question"]
            lang = q.get("language", "en")
            gate = guardrails.check_input(question)
            passages, diag = idx.retrieve_or_refuse(question)
            traduite = False
            try:
                # Meme chemin que /ask : sans cela le banc d'essai mesurerait
                # autre chose que l'application. Un appel de plus par question
                # non anglaise dont la recherche directe a echoue.
                if not passages and lang != "en" and not args.no_translate:
                    question_en, traduite = vers_anglais(question, provider=prov)
                    if traduite:
                        passages, diag = idx.retrieve_or_refuse(question_en)
                if not gate.allowed:
                    text, lat, itok, otok = "[BLOCKED] " + gate.reason, 0.0, 0, 0
                elif not passages:
                    # Hors programme : l'API refuse SANS appeler le modele. Le
                    # banc d'essai doit mesurer ce que fait l'application, pas
                    # autre chose - sinon il note un modele sur des reponses que
                    # l'eleve ne verra jamais. Economise aussi du quota.
                    text = REFUSAL.get(lang, REFUSAL["en"])
                    lat, itok, otok = 0.0, 0, 0
                else:
                    system, user = build_messages(question, passages, lang)
                    if gate.rewrite:
                        system += "\n\nNOTE: " + gate.rewrite
                    r = generate(system, user, provider=prov)
                    text, lat, itok, otok = r.text, r.latency_s, r.in_tokens, r.out_tokens
            except QuotaExhausted as e:
                print(f"\n\nQuota epuise sur {prov} apres {len(out)} reponses.")
                print(f"  {e}")
                print(f"  Les reponses obtenues sont dans {args.out}.")
                print(f"  Relancer la meme commande plus tard : elle reprendra ici.")
                stopped = True
                break
            except ProviderUnreachable as e:
                print(f"\n\n{prov} injoignable apres {len(out)} reponses : {e}")
                stopped = True
                break
            except Exception as e:                      # noqa: BLE001
                text, lat, itok, otok = f"[ERROR] {type(e).__name__}: {e}", 0.0, 0, 0

            refused = not passages
            # Une erreur d'appel n'est ni une reponse ni un refus. La compter
            # comme une reponse gonflait "repond ok" a 25/27 alors que les 25
            # lignes etaient des KeyError : les tableaux doivent l'exclure.
            if text.startswith("[ERROR]"):
                outcome = "error"
            elif text.startswith("[BLOCKED]"):
                outcome = "blocked"
            elif refused:
                outcome = "refusal"
            else:
                outcome = "answer"
            est_reponse = outcome == "answer"
            cited_units = (sorted({int(m) for m in UNIT_RE.findall(text)})
                           if est_reponse else [])
            try:
                eu = int(str(q.get("expected_unit", "") or 0).strip())
            except ValueError:
                eu = 0
            out.append({
                "id": qid, "provider": prov, "language": lang,
                "question": question,
                "expected_unit": eu,
                # Cette question devait-elle recevoir une reponse, vu l'index ?
                "should_answer": eu in indexed_units,
                "in_domain": diag["in_domain"], "best_bm25": diag["best_bm25"],
                "refused": refused,
                "outcome": outcome,
                "translated": traduite,
                # Vide hors d'une vraie reponse. Un refus ne cite rien ; le
                # compter comme "cite" gonflait le score a 30/30.
                "has_citation": bool(CITE_RE.search(text)) if est_reponse else "",
                "cited_units": "|".join(str(u) for u in cited_units),
                # L'unite citee contient-elle vraiment la reponse ? C'est la
                # metrique qui teste l'ancrage, et la seule qui attrape une
                # reponse plausible appuyee sur le mauvais chapitre.
                "unit_ok": (eu in cited_units) if est_reponse else "",
                # La consigne impose UNE citation, en fin de reponse.
                "n_citations": len(UNIT_RE.findall(text)) if est_reponse else "",
                "latency_s": round(lat, 2), "in_tokens": itok, "out_tokens": otok,
                "answer": text.replace("\n", " ")[:2000],
            })
            # Sauvegarde apres CHAQUE reponse : un quota atteint ou une
            # coupure reseau ne doit jamais faire perdre le travail deja fait.
            _save(dest, out)
            print(f"  {prov} {i}/{len(rows)}  {lat:5.2f}s", end="\r")
            # Seuls les vrais appels comptent dans une limite par minute :
            # un refus n'a rien envoye, inutile d'attendre apres lui.
            if lat > 0:
                time.sleep(args.delay)
        print()

    if not out:
        print("Aucune reponse obtenue.")
        return 1
    _save(dest, out)
    print(f"\n{len(out)} reponses dans {dest}")

    # Les lignes relues d'un CSV sont des chaines : on reconvertit avant de
    # compter, sinon le resume plante des qu'il y a eu une reprise.
    def _f(v) -> float:
        try:
            return float(v)
        except (TypeError, ValueError):
            return 0.0

    def _b(v) -> bool:
        return v is True or str(v).strip().lower() in {"true", "1", "yes"}

    # Les appels en erreur sortent des tableaux : un KeyError n'est pas un
    # comportement du tuteur, et le melanger aux refus fausse tout.
    def _out(r):
        return str(r.get("outcome", "answer" if not _b(r.get("refused")) else "refusal"))

    err = [r for r in out if _out(r) == "error"]
    if err:
        print(f"\n{len(err)} appel(s) en ERREUR, exclus des tableaux ci-dessous :")
        vus = set()
        for r in err:
            msg = str(r["answer"])[:100]
            if msg in vus:
                continue
            vus.add(msg)
            print(f"  Q{r['id']} {r['provider']} : {msg}")
        print("  Corriger la cause puis relancer la meme commande : les "
              "questions en erreur seront reprises.")

    # Un compte de refus nu ne dit rien : il melange les refus justes et les
    # refus d'une unite absente de l'index. On publie donc la matrice complete.
    print(f"\n{'modele':10}{'repond ok':>11}{'refuse ok':>11}"
          f"{'REPOND A TORT':>15}{'REFUSE A TORT':>15}")
    print("-" * 62)
    for prov in args.providers.split(","):
        sub = [r for r in out if r["provider"] == prov
               and _out(r) in ("answer", "refusal")]
        if not sub:
            continue
        doit = [r for r in sub if _b(r["should_answer"])]
        non = [r for r in sub if not _b(r["should_answer"])]
        tp = sum(1 for r in doit if not _b(r["refused"]))
        fn = len(doit) - tp
        fp = sum(1 for r in non if not _b(r["refused"]))
        tn = len(non) - fp
        print(f"{prov:10}{tp:>8}/{len(doit):<2}{tn:>8}/{len(non):<2}"
              f"{fp:>15}{fn:>15}")

    print(f"\n{'modele':10}{'citation':>10}{'bonne unite':>13}{'1 citation':>12}"
          f"{'med':>9}{'p90':>9}{'max':>9}")
    print("-" * 72)
    for prov in args.providers.split(","):
        rep = [r for r in out if r["provider"] == prov and _out(r) == "answer"]
        if not rep:
            continue
        lat = sorted(_f(r["latency_s"]) for r in rep if _f(r["latency_s"]) > 0)
        med = lat[len(lat) // 2] if lat else 0.0
        p90 = lat[min(len(lat) - 1, int(0.9 * len(lat)))] if lat else 0.0
        # Le maximum compte autant que la mediane : un seul chargement de
        # modele a coute 98 minutes, et la mediane ne le montre pas.
        print(f"{prov:10}{sum(_b(r['has_citation']) for r in rep):>6}/{len(rep):<3}"
              f"{sum(_b(r['unit_ok']) for r in rep):>9}/{len(rep):<3}"
              f"{sum(1 for r in rep if str(r['n_citations']) == '1'):>8}/{len(rep):<3}"
              f"{med:>8.0f}s{p90:>8.0f}s{lat[-1] if lat else 0:>8.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
