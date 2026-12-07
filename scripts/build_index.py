#!/usr/bin/env python3
"""Construit l'index a partir des PDF REB.

    python scripts/build_index.py --skip-vision   # ~3 min, aucune cle d'API
    python scripts/build_index.py                 # + transcription des 47 pages

Sans --skip-vision, les pages dont la couche texte est cassee par les equations
sont rendues en image et transcrites en markdown/LaTeX par un modele vision.
"""
from __future__ import annotations
import argparse, json, os, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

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

VISION_PROMPT = (
    "Transcribe this textbook page into clean markdown. "
    "Render every equation in LaTeX between $ delimiters. "
    "Render tables as markdown tables. Keep headings. "
    "Output only the transcription, no commentary."
)


def transcribe(pdf: Path, page: int) -> str | None:
    """Transcrit une page via un modele vision. Renvoie None en cas d'echec."""
    try:
        import google.generativeai as genai
        key = os.environ.get("GOOGLE_API_KEY")
        if not key:
            return None
        genai.configure(api_key=key)
        from src.rag.llm import default_model
        model = genai.GenerativeModel(default_model("gemini"))
        png = render_page_png(pdf, page, dpi=200)
        r = model.generate_content([VISION_PROMPT, {"mime_type": "image/png", "data": png}])
        return r.text
    except Exception as e:                       # noqa: BLE001
        print(f"    vision KO p.{page}: {type(e).__name__}", file=sys.stderr)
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

    if not args.skip_vision:
        todo = [p for p in broken
                if (only is None or any(u["unit"] in only and u["start_page"] <= p.page <= u["end_page"]
                                        for u in unit_map))]
        print(f"Transcription vision de {len(todo)} pages...")
        for n, p in enumerate(todo, 1):
            t = transcribe(main_pdf, p.page)
            if t:
                p.text = t
                p.broken = False
            print(f"  {n}/{len(todo)} p.{p.page}", end="\r")
            time.sleep(0.5)          # respect des quotas du palier gratuit
        print()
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
