"""Authentification Firebase avec roles admin / teacher / student.

Les roles sont portes par les custom claims Firebase, definis par un admin.
En l'absence de credentials Firebase, le mode developpement laisse passer un
utilisateur anonyme : pratique pour developper, a desactiver en production.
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
        path = os.environ.get("FIREBASE_CREDENTIALS")
        if not path or not os.path.exists(path):
            return None
        try:
            import firebase_admin
            from firebase_admin import credentials
        except ImportError:
            return None
        _app = firebase_admin.initialize_app(credentials.Certificate(path))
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
