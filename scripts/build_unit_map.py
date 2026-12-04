#!/usr/bin/env python3
"""Construit la carte des unites d'un manuel REB : numero, titre, plage de pages.

    python scripts/build_unit_map.py data/raw/S3_Physics_SB.pdf
    python scripts/build_unit_map.py data/raw/S3_Chemistry_SB.pdf

Ce fichier n'est jamais ecrit a la main : il est derive du PDF, donc le projet
fonctionne sur n'importe quelle matiere et n'importe quel niveau du REB.

Methode. Chercher directement "UNIT 3" sur la page de garde ne marche pas :
selon la matiere, le mot et le numero sont composes en tailles differentes, sur
des lignes differentes, parfois meme dans des blocs separes. On procede donc en
deux temps, en s'appuyant sur ce qui est stable :

  1. le sommaire donne la liste (numero -> intitule) de facon fiable ;
  2. la page de debut est celle ou cet intitule reapparait en gros caracteres.

Le gros caractere est le discriminant : un intitule ne figure en corps 15 ou
plus que sur sa propre page de garde, jamais dans le corps du texte.
"""
from __future__ import annotations
import argparse, json, re, unicodedata
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
SMALL = {"and", "of", "the", "in", "on", "to", "for", "a", "an", "or", "with", "its"}
TITLE_SIZE = 15.0      # taille minimale d'un intitule sur sa page de garde
TOC_MIN_HITS = 3       # une page citant 3 unites ou plus est un sommaire


def norm(s: str) -> str:
    """Forme comparable : majuscules, sans ponctuation ni espaces multiples."""
    s = "".join(c for c in s if unicodedata.category(c)[0] != "C")
    return re.sub(r"[^A-Z0-9]+", " ", s.upper()).strip()


def clean_title(t: str) -> str:
    """Retire controles, points de conduite et numero de page, puis casse de titre."""
    t = "".join(c for c in t if unicodedata.category(c)[0] != "C")
    t = t.replace("’", "'").replace("�", "")
    t = re.sub(r"[─-▟]+", "", t)
    t = re.sub(r"\.{2,}", "", t)
    t = re.sub(r"\s*\d+\s*$", "", t)
    t = " ".join(t.split()).strip(" .:-")
    words, out = t.split(), []
    for i, w in enumerate(words):
        lw = w.lower()
        if i > 0 and lw in SMALL:
            out.append(lw)
        elif "-" in w:
            out.append("-".join(p.capitalize() for p in w.split("-")))
        else:
            out.append(w.capitalize())
    return " ".join(out)


def read_toc(doc, keyword: str, scan: int = 15):
    """Renvoie (titres, derniere page de sommaire)."""
    # Le manuel de mathematiques ecrit "UNIT 1O" avec la lettre O au lieu du
    # zero. On accepte la coquille plutot que de perdre une unite entiere.
    pat = re.compile(rf"(?i){keyword}\s*([0-9O]+)\s*[:.\t ]\s*([^\n]*)")
    titles: dict[int, str] = {}
    last_toc = 0
    for i in range(min(scan, len(doc))):
        text = doc[i].get_text("text")
        hits = pat.findall(text)
        if len(hits) >= TOC_MIN_HITS:
            last_toc = i + 1
            for num, raw in hits:
                num = num.upper().replace("O", "0")
                if not num.isdigit():
                    continue
                n, t = int(num), clean_title(raw)
                if t and n not in titles:
                    titles[n] = t
    return titles, last_toc


def large_text(page) -> str:
    """Texte de la page compose en gros caracteres uniquement."""
    parts = []
    for blk in page.get_text("dict")["blocks"]:
        for line in blk.get("lines", []):
            for sp in line.get("spans", []):
                if sp["size"] >= TITLE_SIZE:
                    parts.append(sp["text"])
    return norm(" ".join(parts))


def _title_matches(title: str, text: str, ratio: float = 0.8) -> bool:
    """Correspondance tolerante entre un intitule et le texte d'une page.

    Absorbe les ecarts entre sommaire et page de garde (la physique ecrit
    PRINCIPLES puis PRINCIPLE), mais exige le mot distinctif : sans cela
    "Nitrogen and its Inorganic Compounds" se confondrait avec "Carbon and its
    Inorganic Compounds", qui partagent trois mots sur cinq.
    """
    toks = [w for w in title.split() if len(w) > 2]
    if not toks:
        return False
    if toks[0] not in text:            # le premier mot porte le sens
        return False
    present = sum(1 for w in toks if w in text)
    return present / len(toks) >= ratio


def build(pdf: Path, keyword: str) -> list[dict]:
    doc = pymupdf.open(pdf)
    titles, last_toc = read_toc(doc, keyword)
    if not titles:
        raise SystemExit(f"Sommaire introuvable avec le mot-cle '{keyword}'. "
                         f"Essayer --keyword CHAPTER.")

    # Trois signaux, du plus fiable au plus tolerant. Aucun ne suffit seul :
    #  - la chimie compose le numero trop petit pour le signal 1 ;
    #  - la physique ecrit "PRINCIPLES" au sommaire et "PRINCIPLE" sur la page
    #    de garde, ce qui fait echouer le signal 2.
    starts: dict[int, int] = {}
    for i in range(last_toc, len(doc)):
        big = large_text(doc[i])
        if not big:
            continue
        for n, t in titles.items():
            if n in starts:
                continue
            nt = norm(t)
            if not nt:
                continue
            hit = (
                re.search(rf"\b{keyword}\s*{n}\b", big) is not None   # 1. numero en gros
                or nt in big                                           # 2. intitule exact
                or _title_matches(nt, big)                             # 3. intitule approchant
            )
            if hit:
                starts[n] = i + 1

    missing = sorted(set(titles) - set(starts))
    units = [{"unit": n, "start_page": starts[n], "title": titles[n]}
             for n in sorted(starts)]
    units.sort(key=lambda u: u["start_page"])
    for k, u in enumerate(units):
        u["end_page"] = (units[k + 1]["start_page"] - 1) if k + 1 < len(units) else len(doc)
        u["pages"] = u["end_page"] - u["start_page"] + 1
    units.sort(key=lambda u: u["unit"])
    doc.close()
    return units, missing, last_toc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--keyword", default="UNIT")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    pdf = Path(args.pdf)
    if not pdf.exists():
        print(f"Introuvable : {pdf}. Lancer d'abord scripts/fetch_corpus.sh")
        return 1

    units, missing, last_toc = build(pdf, args.keyword)
    out = Path(args.out) if args.out else ROOT / "data" / f"unit_map_{pdf.stem.lower()}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(units, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"{pdf.name} : {len(units)} unites (sommaire jusqu'a la page {last_toc})\n")
    print(f"{'U':<4}{'pages':<12}{'nb':<5}titre")
    print("-" * 72)
    for u in units:
        print(f"{u['unit']:<4}{str(u['start_page'])+'-'+str(u['end_page']):<12}{u['pages']:<5}{u['title']}")
    total = sum(u["pages"] for u in units)
    print(f"\n{total} pages de contenu")
    if missing:
        print(f"ATTENTION : page de debut introuvable pour les unites {missing}.")
    bad = [u["unit"] for u in units if u["pages"] <= 0]
    if bad:
        print(f"ATTENTION : plage de pages incoherente pour les unites {bad}.")
    print(f"Ecrit dans {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
