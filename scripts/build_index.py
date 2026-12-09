#!/usr/bin/env python3
"""Construit l'index a partir des PDF REB.

    python scripts/build_index.py --skip-vision   # ~3 min, aucune cle d'API
    python scripts/build_index.py                 # + transcription des 47 pages

Sans --skip-vision, les pages dont la couche texte est cassee par les equations
sont rendues en image et transcrites en markdown/LaTeX par un modele vision.
"""
from __future__ import annotations
import argparse, json, os, re, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# .env n'etait charge nulle part ici, alors que main.py et llm.py le font.
# GOOGLE_API_KEY etait donc absente de l'environnement, transcribe() renvoyait
# None a sa premiere ligne, et les 47 pages echouaient sans un mot.
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

# Une fois le modele d'embedding en cache, inutile d'interroger huggingface.co
# a chaque lancement : sur reseau lent ou coupe, cela ajoute de longues
# attentes avant meme de commencer. Mettre HF_HUB_OFFLINE=0 pour le premier
# telechargement ou pour forcer une mise a jour.
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

from src.ingest.extract import extract_pages, render_page_png          # noqa: E402
from src.ingest.chunk import build_chunks, load_unit_map, dump         # noqa: E402
from src.rag.index import HybridIndex                                  # noqa: E402
from scripts.build_unit_map import build as build_unit_map             # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
EMBED_MODEL = "BAAI/bge-small-en-v1.5"   # 384 dim, rapide sur CPU

# Les transcriptions reussies sont gardees sur disque. Sur une liaison
# instable, une reconstruction peut echouer a la 40e page ; sans ce cache,
# les 39 premieres etaient a repayer. Avec lui, chaque relance ne demande que
# ce qui manque, et la reparation devient cumulative.
CACHE = ROOT / "data" / "vision_cache"

VISION_PROMPT = (
    "Transcribe this textbook page into clean markdown. "
    "Render every equation in LaTeX between $ delimiters. "
    "Render tables as markdown tables. Keep headings. "
    "Output only the transcription, no commentary."
)


# Meme delai que src/rag/llm.py : sans plafond, le client peut pendre plusieurs
# minutes sur un reseau instable au lieu d'echouer franchement (R-16).
VISION_TIMEOUT_S = int(os.environ.get("LLM_TIMEOUT_S", "60"))


def transcribe(pdf: Path, page: int, essais: int = 2) -> tuple[str | None, bool]:
    """Transcrit une page via un modele vision.

    Renvoie (texte, venait_du_cache). texte vaut None en cas d'echec.
    """
    garde = CACHE / f"{pdf.stem}_p{page}.md"
    if garde.exists():
        deja = garde.read_text(encoding="utf-8")
        if deja.strip():
            return deja, True
    for essai in range(1, essais + 1):
        t = _appel_vision(pdf, page)
        if t:
            CACHE.mkdir(parents=True, exist_ok=True)
            garde.write_text(t, encoding="utf-8")
            return t, False
        if essai < essais:
            # Une coupure breve ne doit pas condamner la page.
            time.sleep(3)
    return None, False


def _appel_vision(pdf: Path, page: int) -> str | None:
    try:
        import google.generativeai as genai
        key = os.environ.get("GOOGLE_API_KEY")
        if not key:
            print("    vision KO : GOOGLE_API_KEY absente de l'environnement",
                  file=sys.stderr)
            return None
        # REST plutot que gRPC, pour la raison donnee dans src/rag/llm.py :
        # gRPC supporte mal les reseaux instables et echoue en pendant.
        genai.configure(api_key=key, transport="rest")
        from src.rag.llm import default_model
        model = genai.GenerativeModel(default_model("gemini"))
        png = render_page_png(pdf, page, dpi=200)
        r = model.generate_content(
            [VISION_PROMPT, {"mime_type": "image/png", "data": png}],
            request_options={"timeout": VISION_TIMEOUT_S})
        return r.text
    except Exception as e:                       # noqa: BLE001
        # Le type seul ne suffit pas a distinguer un quota epuise d'une page
        # illisible, et la difference decide s'il faut relancer.
        print(f"    vision KO p.{page}: {type(e).__name__}: {str(e)[:140]}",
              file=sys.stderr)
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-vision", action="store_true",
                    help="n'appelle aucun modele vision ; les equations restent cassees")
    ap.add_argument("--limit-units", type=str, default="",
                    help="ex. 3,9,10 pour n'indexer que ces unites (unites sans equations)")
    ap.add_argument("--pdf", default="data/raw/S3_Physics_SB.pdf",
                    help="manuel a indexer ; fonctionne pour n'importe quelle matiere REB")
    ap.add_argument("--subject", default="",
                    help="etiquette de matiere ; deduite du nom du fichier par defaut")
    ap.add_argument("--wide-damage", action="store_true",
                    help="transcrire aussi les pages ne portant QU'UNE equation "
                         "eclatee. Le detecteur d'origine en exige plusieurs, ce "
                         "qui laisse 14 pages non reparees, dont celles du "
                         "rapport de spires et de P = I2R.")
    ap.add_argument("--vision-delay", type=float, default=4.0,
                    help="secondes entre deux appels vision. Le palier gratuit "
                         "limite les requetes PAR MINUTE : 4 s tient sous 15 "
                         "req/min. Baisser seulement sur un palier payant.")
    ap.add_argument("--no-embeddings", action="store_true",
                    help="index BM25 seul : evite d'installer torch (~2,5 Go). "
                         "Suffisant pour une premiere tranche verticale.")
    args = ap.parse_args()

    main_pdf = Path(args.pdf)
    if not main_pdf.is_absolute():
        main_pdf = ROOT / main_pdf
    if not main_pdf.exists():
        print(f"Corpus absent : {main_pdf}\nLance d'abord : bash scripts/fetch_corpus.sh")
        return 1

    subject = args.subject or main_pdf.stem.replace("_SB", "").replace("_", " ")

    # La carte des unites est derivee du PDF, jamais ecrite a la main : le
    # projet fonctionne ainsi sur n'importe quelle matiere du REB.
    map_path = ROOT / "data" / f"unit_map_{main_pdf.stem.lower()}.json"
    if not map_path.exists():
        print(f"Carte des unites absente, generation depuis {main_pdf.name}...")
        units, missing, _ = build_unit_map(main_pdf, "UNIT")
        map_path.write_text(json.dumps(units, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  {len(units)} unites detectees"
              + (f" (manquantes : {missing})" if missing else ""))
    unit_map = load_unit_map(map_path)
    only = {int(x) for x in args.limit_units.split(",") if x.strip()} if args.limit_units else None

    print(f"Lecture de {main_pdf.name}...")
    pages = extract_pages(main_pdf)
    broken = [p for p in pages if p.broken]
    print(f"  {len(pages)} pages, {len(broken)} a equations cassees")

    # Le detecteur de src/ingest/extract.py ne retient une page que si elle
    # porte PLUSIEURS suites de glyphes isoles. Mesure sur les 223 pages :
    # 57 en portent au moins une, 43 au moins deux. Les pages a formule unique
    # sont donc invisibles, et ce sont celles des formules les plus demandees,
    # pages imprimees 132, 137 et 142. On ne change pas le detecteur, qui a
    # produit les chiffres deja publies : on ajoute un drapeau explicite.
    GLYPHES = re.compile(r"(?:(?<![A-Za-z])[A-Za-z](?:\s|\n)){3,}")
    if args.wide_damage:
        deja = {id(x) for x in broken}
        en_plus = [x for x in pages
                   if id(x) not in deja and GLYPHES.search(x.text)]
        broken = sorted(broken + en_plus, key=lambda x: x.page)
        print(f"  --wide-damage : +{len(en_plus)} pages a formule unique, "
              f"{len(broken)} au total")

    repares: list[int] = []
    echecs: list[int] = []
    trop_court: list[int] = []
    if not args.skip_vision and not os.environ.get("GOOGLE_API_KEY"):
        print("GOOGLE_API_KEY absente : la passe vision ne peut pas tourner.")
        print("  Soit l'ajouter dans .env a la racine du projet,")
        print("  soit relancer avec --skip-vision en acceptant les equations")
        print("  degradees. Rien n'a ete ecrit.")
        return 1

    if not args.skip_vision:
        todo = [p for p in broken
                if (only is None or any(u["unit"] in only and u["start_page"] <= p.page <= u["end_page"]
                                        for u in unit_map))]
        print(f"Transcription vision de {len(todo)} pages...")
        for n, p in enumerate(todo, 1):
            t, du_cache = transcribe(main_pdf, p.page)
            etat = "echec"
            # La transcription REMPLACE le texte de la page. Une reponse tronquee
            # ou un refus poli du modele effacerait donc la page entiere sans
            # que rien ne le signale. En dessous de 40 % de la longueur
            # d'origine, on garde le texte casse : visible vaut mieux qu'absent.
            if t and len(t) >= 0.4 * len(p.text):
                p.text = t
                p.broken = False
                repares.append(p.page)
                etat = "cache" if du_cache else "ok"
            elif t:
                trop_court.append(p.page)
                etat = "trop court"
            else:
                echecs.append(p.page)
            # Pas de \r : il ramene le curseur en debut de ligne et la
            # prochaine erreur ecrite sur stderr ecrase la precedente. Une
            # ligne par page, c'est 47 lignes et un diagnostic lisible.
            print(f"  {n}/{len(todo)} p.{p.page} {etat}")
            # Rien n'a ete demande au reseau quand la page venait du cache.
            if not du_cache:
                time.sleep(args.vision_delay)
        print()
        print(f"Cache des transcriptions : {CACHE}")
        print(f"Transcription : {len(repares)} reussies, "
              f"{len(trop_court)} trop courtes (texte d'origine conserve), "
              f"{len(echecs)} en echec")
        if echecs:
            print(f"  echecs : pages PDF {echecs}")
        if trop_court:
            print(f"  trop courtes : pages PDF {trop_court}")
        # Un index a moitie repare n'est pas un index repare. Sans ce decompte,
        # un quota epuise a la 12e page passait inapercu et le chiffre publie
        # aurait ete faux.
        if len(repares) < len(todo):
            print("  ATTENTION : index PARTIELLEMENT repare. Relancer pour "
                  "completer, ou l'ecrire dans la documentation avant de "
                  "publier un chiffre sur les equations.")
    else:
        print("Vision ignoree (--skip-vision) : les equations resteront degradees.")

    if only:
        keep = {u["unit"] for u in unit_map if u["unit"] in only}
        pages = [p for p in pages
                 if any(u["unit"] in keep and u["start_page"] <= p.page <= u["end_page"]
                        for u in unit_map)]
        print(f"Restreint aux unites {sorted(keep)} : {len(pages)} pages")

    chunks = build_chunks(pages, unit_map, subject=subject)
    print(f"{len(chunks)} morceaux")
    OUT.mkdir(parents=True, exist_ok=True)
    dump(chunks, OUT / "chunks_raw.json")
    # Trace de ce que la passe vision a reellement fait, a cote de l'index
    # qu'elle a produit : sans elle, rien ne distingue un index repare d'un
    # index construit avec --skip-vision (R-20, meme raison que les seuils).
    (OUT / "vision_pages.json").write_text(json.dumps({
        "skip_vision": bool(args.skip_vision),
        "broken_detected": len(broken),
        "repaired_pdf_pages": repares,
        "failed_pdf_pages": echecs,
        "too_short_pdf_pages": trop_court,
    }, indent=1), encoding="utf-8")

    if args.no_embeddings:
        print("Index BM25 seul (--no-embeddings). Recherche lexicale uniquement.")
        embed, name = None, ""
    else:
        print(f"Embeddings ({EMBED_MODEL}, CPU)...")
        try:
            from sentence_transformers import SentenceTransformer
            import numpy as np
            model = SentenceTransformer(EMBED_MODEL)
            embed = lambda texts: np.asarray(
                model.encode(texts, batch_size=32, show_progress_bar=True))
            name = EMBED_MODEL
        except ImportError:
            print("  sentence-transformers absent -> repli sur BM25 seul.")
            print("  Pour activer le dense : pip install -r requirements.txt")
            embed, name = None, ""

    idx = HybridIndex.build([c.__dict__ for c in chunks], embed_fn=embed, model_name=name)
    idx.save(OUT)
    print(f"\nIndex ecrit dans {OUT}")

    # Sonde "dans le programme" tiree du contenu reellement indexe, pour que la
    # verification reste juste meme avec --limit-units.
    probe = chunks[0].unit_title if chunks else "physics"
    print("\nVerification :")
    for q in (f"Explain {probe}", "What is the capital of France?"):
        passages, diag = idx.retrieve_or_refuse(q, k=1)
        verdict = "repond" if passages else "REFUSE"
        print(f"  [{verdict}] bm25={diag['best_bm25']:.2f}  {q}")
        for c in passages:
            print(f"            Unit {c['unit']} p.{c.get('printed_page', c['page'])}"
                  f" (PDF p.{c['page']})  {' '.join(c['text'].split())[:48]}...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
