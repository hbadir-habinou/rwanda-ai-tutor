"""Decoupage en morceaux, avec les metadonnees exigees par la Phase 2 :
matiere, theme (unite) et page.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
import json
import re
import unicodedata
from pathlib import Path


def clean_text(t: str) -> str:
    """Retire les caracteres de controle laisses par l'extraction PDF.

    Les manuels REB laissent des U+0008 en fin de titre d'unite. Sans ce
    nettoyage ils se retrouvent dans les citations affichees a l'eleve et
    dans le contexte envoye au modele.
    """
    return "".join(c for c in t if unicodedata.category(c)[0] != "C" or c in "\n\t")


@dataclass
class Chunk:
    id: str
    text: str
    source: str
    subject: str
    unit: int
    unit_title: str
    page: int            # index PDF, pour retrouver la source dans le fichier
    printed_page: int    # numero imprime, celui qu'on montre a l'eleve
    language: str = "en"

    def citation(self) -> str:
        return f"Unit {self.unit} — {self.unit_title}, p. {self.printed_page}"


def load_unit_map(path: str | Path) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def unit_for_page(page: int, unit_map: list[dict]) -> dict | None:
    for u in unit_map:
        if u["start_page"] <= page <= u["end_page"]:
            return u
    return None


def split_text(text: str, target: int = 900, overlap: int = 150) -> list[str]:
    """Decoupe en morceaux d'environ 900 caracteres, avec recouvrement.

    Les PDF REB sortent une ligne par "\n" sans ligne vide entre paragraphes,
    donc on ne peut pas se fier aux paragraphes. On regroupe par phrases.
    """
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text).strip()
    if not text:
        return []

    # unites = paragraphes s'il y en a, sinon phrases, sinon lignes
    units = [u.strip() for u in re.split(r"\n\s*\n", text) if u.strip()]
    if len(units) <= 1:
        units = [u.strip() for u in re.split(r"(?<=[.!?:])\s+", text.replace("\n", " "))
                 if u.strip()]

    chunks, buf = [], ""
    for u in units:
        if buf and len(buf) + len(u) + 1 > target:
            chunks.append(buf)
            buf = (buf[-overlap:].lstrip() + " " + u) if overlap else u
        else:
            buf = f"{buf} {u}".strip() if buf else u
    if buf:
        chunks.append(buf)
    return chunks


def build_chunks(pages, unit_map, subject="Physics S3") -> list[Chunk]:
    out = []
    for pg in pages:
        u = unit_for_page(pg.page, unit_map)
        if u is None:          # pages liminaires : couverture, sommaire, preface
            continue
        for k, piece in enumerate(split_text(pg.text)):
            if len(piece) < 120:     # trop court pour etre utile
                continue
            out.append(Chunk(
                id=f"{pg.source}:{pg.page}:{k}",
                text=clean_text(piece),
                source=pg.source,
                subject=subject,
                unit=u["unit"],
                unit_title=clean_text(u["title"]).strip(),
                page=pg.page,
                printed_page=getattr(pg, "printed_page", pg.page),
            ))
    return out


def dump(chunks: list[Chunk], path: str | Path) -> None:
    Path(path).write_text(
        json.dumps([asdict(c) for c in chunks], ensure_ascii=False, indent=1),
        encoding="utf-8")
