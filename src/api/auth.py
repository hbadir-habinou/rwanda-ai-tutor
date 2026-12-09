"""Authentification Firebase avec roles admin / teacher / student.

Les roles sont portes par les custom claims Firebase, definis par un admin.
En l'absence de credentials Firebase, le mode developpement laisse passer un
utilisateur anonyme : pratique pour developper, a desactiver en production.

Deux facons de fournir les credentials, dans cet ordre :
  FIREBASE_CREDENTIALS_JSON = le contenu du fichier de compte de service
  FIREBASE_CREDENTIALS      = le chemin vers ce fichier
La premiere existe pour l'hebergement : un Space ou un conteneur n'a pas de
fichier a lui, mais il a des secrets, et une cle privee n'a rien a faire dans
un depot. En local, le chemin reste le plus simple.
"""
from __future__ import annotations
import os
from dataclasses import dataclass
from fastapi import Depends, HTTPException, Request

ROLES = ("admin", "teacher", "student")


@dataclass
class User:
    uid: str
    email: str | None
    role: str


_app = None


def _firebase():
    """Renvoie l'app Firebase, ou None si l'authentification n'est pas configuree.

    firebase-admin ne fait pas partie de requirements-min.txt : quelqu'un qui
    suit le demarrage rapide du README ne l'a pas installe. Son absence doit
    faire basculer en mode developpement, pas planter a la premiere question.
    """
    global _app
    if _app is None:
        brut = os.environ.get("FIREBASE_CREDENTIALS_JSON")
        chemin = os.environ.get("FIREBASE_CREDENTIALS")
        if not brut and (not chemin or not os.path.exists(chemin)):
            return None
        try:
            import firebase_admin
            from firebase_admin import credentials
        except ImportError:
            return None
        try:
            if brut:
                import json
                cle = credentials.Certificate(json.loads(brut))
            else:
                cle = credentials.Certificate(chemin)
            _app = firebase_admin.initialize_app(cle)
        except Exception as e:                           # noqa: BLE001
            # Un secret mal colle ne doit pas rendre le tuteur inutilisable :
            # on repasse en anonyme, et la raison se lit dans les journaux.
            print(f"Firebase non initialise : {type(e).__name__}: {e}")
            return None
    return _app


def current_user(request: Request) -> User:
    header = request.headers.get("authorization", "")
    token = header[7:] if header.lower().startswith("bearer ") else ""

    if _firebase() is None:
        if os.environ.get("ALLOW_ANONYMOUS", "1") == "1":
            return User("dev-user", None, "student")
        raise HTTPException(503, "Firebase non configure")

    # Firebase configure mais aucun jeton presente : c'est un eleve qui n'a
    # pas de compte, pas une tentative d'intrusion. Le refuser casserait
    # l'usage principal du produit. Un jeton INVALIDE, lui, est rejete.
    if not token:
        if os.environ.get("ALLOW_ANONYMOUS", "1") == "1":
            return User("anonymous", None, "student")
        raise HTTPException(401, "Authentification requise")

    from firebase_admin import auth as fb_auth
    try:
        claims = fb_auth.verify_id_token(token)
    except Exception:                                   # noqa: BLE001
        raise HTTPException(401, "Jeton invalide")
    role = claims.get("role", "student")
    return User(claims["uid"], claims.get("email"), role if role in ROLES else "student")


def require(*allowed: str):
    def dep(user: User = Depends(current_user)) -> User:
        if user.role not in allowed:
            raise HTTPException(403, f"Role {user.role} non autorise")
        return user
    return dep
