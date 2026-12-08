#!/usr/bin/env python3
"""Attribue les roles admin / teacher / student aux comptes de demonstration.

    python scripts/seed_roles.py

Les custom claims Firebase ne se definissent PAS depuis la console : seul
l'Admin SDK le peut. C'est l'etape qui fait passer l'authentification de
"implementee" a "demontree", et sans elle les trois comptes ont tous le role
student par defaut.

Exige FIREBASE_CREDENTIALS dans .env, pointant vers la cle de compte de
service, et `pip install firebase-admin`.

Un jeton deja emis garde ses anciens claims : apres execution, se deconnecter
et se reconnecter pour que le nouveau role apparaisse.
"""
from __future__ import annotations
import os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Comptes de demonstration. Les adresses ne recoivent pas de courrier : la
# connexion se fait par mot de passe, pas par lien, voir docs/09_logbook.md.
COMPTES = {
    "admin@test.rw":   "admin",
    "teacher@test.rw": "teacher",
    "student@test.rw": "student",
}


def main() -> int:
    chemin = os.environ.get("FIREBASE_CREDENTIALS")
    if not chemin or not Path(chemin).exists():
        print("FIREBASE_CREDENTIALS absente de .env, ou le fichier n'existe pas.")
        print("  Attendu : le JSON de compte de service, par exemple")
        print("  FIREBASE_CREDENTIALS=secrets/rwanda-ai-tutor-firebase-adminsdk.json")
        return 1
    try:
        import firebase_admin
        from firebase_admin import credentials, auth
    except ImportError:
        print("firebase-admin n'est pas installe :  pip install firebase-admin")
        return 1

    firebase_admin.initialize_app(credentials.Certificate(chemin))

    sortie = 0
    for email, role in COMPTES.items():
        try:
            u = auth.get_user_by_email(email)
        except auth.UserNotFoundError:
            print(f"  {email:<18} ABSENT — le creer dans la console Firebase")
            sortie = 1
            continue
        auth.set_custom_user_claims(u.uid, {"role": role})
        verif = auth.get_user(u.uid).custom_claims or {}
        etat = "ok" if verif.get("role") == role else f"ECHEC ({verif})"
        print(f"  {email:<18} role={role:<8} {etat}")

    print("\nSe deconnecter puis se reconnecter dans l'application : un jeton")
    print("deja emis porte encore l'ancien role.")
    return sortie


if __name__ == "__main__":
    raise SystemExit(main())
