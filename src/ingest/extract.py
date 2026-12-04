"""Extraction du texte des PDF REB.

Probleme central : la couche texte des manuels REB est correcte pour la prose
mais detruite pour les equations. 'x2 + 12x + 36' sort en glyphes separes,
un par ligne, dans le desordre. On detecte ces pages et on les repasse par un
modele vision.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
import pymupdf


SHORT_LINE_MAX = 3      # une ligne de 3 caracteres ou moins = glyphe isole
BROKEN_THRESHOLD = 0.35  # au-dela, la page est consideree cassee


@dataclass
class Page:
    source: str
    page: int          # numero de page PDF, 1-indexe
    text: str
    broken: bool       # couche texte cassee par des equations
    short_ratio: float


def page_is_broken(text: str) -> tuple[bool, float]:
    """Mesure la proportion de lignes tres courtes, signature des equations eclatees."""
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    if not lines:
        return True, 1.0
    ratio = sum(1 for l in lines if len(l) <= SHORT_LINE_MAX) / len(lines)
    return ratio >= BROKEN_THRESHOLD, round(ratio, 3)


def extract_pages(pdf_path: str | Path) -> list[Page]:
    """Extrait chaque page avec son diagnostic de qualite."""
    pdf_path = Path(pdf_path)
    doc = pymupdf.open(pdf_path)
    out = []
    for i in range(len(doc)):
        text = doc[i].get_text("text")
        broken, ratio = page_is_broken(text)
        out.append(Page(pdf_path.name, i + 1, text, broken, ratio))
    doc.close()
    return out


def render_page_png(pdf_path: str | Path, page_number: int, dpi: int = 200) -> bytes:
    """Rend une page en image, pour la transcription vision."""
    doc = pymupdf.open(pdf_path)
    pix = doc[page_number - 1].get_pixmap(dpi=dpi)
    data = pix.tobytes("png")
    doc.close()
    return data


if __name__ == "__main__":
    import sys, json
    pages = extract_pages(sys.argv[1])
    broken = [p for p in pages if p.broken]
    print(f"{len(pages)} pages, {len(broken)} cassees ({100*len(broken)//len(pages)}%)")
    print(json.dumps([asdict(p) | {"text": p.text[:80]} for p in broken[:3]], indent=2))
