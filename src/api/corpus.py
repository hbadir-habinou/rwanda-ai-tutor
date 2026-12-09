"""Recupere l'index au demarrage quand il n'est pas dans l'image.

Le corpus extrait est du contenu REB. R-12 dit qu'il n'est pas publie, et un
Space public expose chacun de ses fichiers. L'index vit donc dans un depot de
donnees PRIVE, telecharge au demarrage avec un jeton pose en secret du Space.

Deux variables d'environnement, toutes deux en secret cote Space :
    INDEX_DATASET = utilisateur/rwanda-ai-tutor-index
    HF_TOKEN      = jeton a droits de lecture sur ce depot

Sans elles, rien ne se passe : l'index local est utilise s'il existe, sinon
/ask repond deja une erreur explicite.

Le telechargement est une simple requete HTTPS, pas un appel a
huggingface_hub. main.py pose HF_HUB_OFFLINE=1 pour que sentence-transformers
cesse d'interroger huggingface.co a chaque chargement du modele (R-14), et ce
drapeau est lu a l'import par plusieurs modules de la bibliotheque : le
desactiver le temps d'un appel ne les atteint pas tous, et le telechargement
echouait en LocalEntryNotFoundError. Quatre fichiers d'un megaoctet au total
ne justifient pas cette machinerie.
"""
from __future__ import annotations
import os
from pathlib import Path

# Les seuls fichiers que HybridIndex.load() ouvre. Le vocabulaire est
# reconstruit a partir des morceaux, et chunks_raw.json reste hors ligne.
FICHIERS = ("chunks.json", "meta.json", "embeddings.npy", "bm25.pkl")


def assurer_index(dossier: Path) -> str:
    """Renvoie ce qui a ete fait, pour que le journal de demarrage le dise."""
    if (dossier / "chunks.json").exists():
        return "index local"
    depot = os.environ.get("INDEX_DATASET")
    jeton = os.environ.get("HF_TOKEN")
    if not depot or not jeton:
        return "aucun index, et pas de depot configure"
    try:
        import requests
        dossier.mkdir(parents=True, exist_ok=True)
        base = f"https://huggingface.co/datasets/{depot}/resolve/main/"
        # requests retire l'en-tete Authorization quand la redirection mene a
        # un autre domaine : l'URL du CDN est deja signee, c'est le
        # comportement voulu.
        entetes = {"Authorization": f"Bearer {jeton}"}
        octets = 0
        for nom in FICHIERS:
            r = requests.get(base + nom, headers=entetes, timeout=120)
            r.raise_for_status()
            (dossier / nom).write_bytes(r.content)
            octets += len(r.content)
        return (f"index telecharge depuis {depot} : "
                f"{len(FICHIERS)} fichiers, {octets/1024:.0f} ko")
    except Exception as e:                                       # noqa: BLE001
        # Un echec ici doit se lire dans les journaux du Space, pas se
        # transformer en 500 silencieux a la premiere question.
        return f"telechargement impossible : {type(e).__name__}: {e}"
