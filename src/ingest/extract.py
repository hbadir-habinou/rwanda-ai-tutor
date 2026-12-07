"""Extraction du texte des PDF REB.

Probleme central : la couche texte des manuels REB est correcte pour la prose
mais detruite pour les equations. 'x2 + 12x + 36' sort en glyphes separes,
un par ligne, dans le desordre. On detecte ces pages et on les repasse par un
modele vision.
"""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass, asdict
from pathlib import Path
import re
import pymupdf


SHORT_LINE_MAX = 3      # une ligne de 3 caracteres ou moins = glyphe isole
BROKEN_THRESHOLD = 0.35  # au-dela, la page est consideree cassee


@dataclass
class Page:
    source: str
    page: int           # index dans le fichier PDF, 1-indexe
    printed_page: int   # numero imprime sur la page, celui que lit l'eleve
    text: str
    broken: bool        # couche texte cassee par des equations
    short_ratio: float


def detect_page_offset(doc) -> int:
    """Ecart entre l'index PDF et le numero imprime sur la page.

    Les manuels REB comptent six pages de garde avant la page 1 : la page 47
    du fichier porte le numero 41. Citer l'index du fichier envoie l'eleve et
    l'enseignant au mauvais endroit dans leur livre, ce qui vide la citation
    de son interet. On mesure donc l'ecart reel au lieu de le supposer nul.
    """
    offs: Counter[int] = Counter()
    for i in range(len(doc)):
        lines = [l.strip() for l in doc[i].get_text("text").split("\n") if l.strip()]
        for line in lines[:3] + lines[-3:]:
            if re.fullmatch(r"\d{1,3}", line):
                offs[i + 1 - int(line)] += 1
    if not offs:
        return 0
    off, n = offs.most_common(1)[0]
    # On n'applique l'ecart que s'il est franchement dominant : sinon on a
    # ramasse des nombres du corps du texte, pas une pagination.
    return off if n >= 0.3 * len(doc) else 0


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
    offset = detect_page_offset(doc)
    out = []
    for i in range(len(doc)):
        text = doc[i].get_text("text")
        broken, ratio = page_is_broken(text)
        out.append(Page(pdf_path.name, i + 1, max(1, i + 1 - offset), text, broken, ratio))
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
