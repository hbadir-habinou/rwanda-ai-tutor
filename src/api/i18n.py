"""Chaines traduites cote serveur.

Lit les memes fichiers que l'interface, src/i18n/*.json, pour qu'une phrase
vue par un eleve n'existe qu'a un seul endroit. Un relecteur kinyarwanda qui
corrige le fichier corrige du meme coup les messages du serveur.
"""
from __future__ import annotations
import json
from pathlib import Path

DOSSIER = Path(__file__).resolve().parents[2] / "src" / "i18n"
# Liste fermee : la langue sert a construire un nom de fichier, elle ne doit
# jamais venir telle quelle d'une requete. /ask la valide deja, mais ce module
# peut etre appele d'ailleurs.
LANGUES = ("en", "rw", "fr")
_cache: dict[str, dict] = {}


def charge(langue: str) -> dict:
    if langue not in LANGUES:
        langue = "en"
    if langue not in _cache:
        try:
            _cache[langue] = json.loads(
                (DOSSIER / f"{langue}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _cache[langue] = {}
    return _cache[langue]


def tr(cle: str, langue: str = "en") -> str:
    """La langue demandee, sinon l'anglais, sinon la cle : jamais un blanc."""
    v = charge(langue).get(cle)
    if not isinstance(v, str):
        v = charge("en").get(cle)
    return v if isinstance(v, str) else cle
