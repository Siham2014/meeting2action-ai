"""Mécanisme de rôle explicite du **mode démonstration**.

⚠️ Ce mécanisme est un dispositif de démonstration destiné à illustrer la
séparation des droits (organisateur / collaborateur / jury). **Il ne remplace
PAS une authentification de production** : il n'y a ni mot de passe, ni jeton,
ni vérification de session, ni signature. En production, il faudra remplacer
ce fichier par une vraie authentification (OIDC/JWT, contrôle de session,
mots de passe hachés) et conserver les mêmes dépendances de route.

Fonctionnement :
- le rôle est transmis par l'en-tête HTTP ``X-Demo-Role`` ;
- s'il est absent, le rôle par défaut ``DEMO_DEFAULT_ROLE`` (``organizer``)
  est utilisé afin que la démo fonctionne sans configuration ;
- un rôle inconnu renvoie HTTP 400.
"""

from __future__ import annotations

from typing import Callable, Iterable

from fastapi import Depends, Request

from .config import settings
from .enums import Role
from .errors import ForbiddenError, RoleError

ROLE_HEADER = "X-Demo-Role"

# Matrice des droits du mode démonstration.
PERMISSIONS: dict[str, frozenset[Role]] = {
    # Consultation (jury inclus) : tous les rôles.
    "read": frozenset({Role.ORGANIZER, Role.COLLABORATOR, Role.VIEWER}),
    # Création de réunion, extraction, édition/approbation des propositions,
    # revue finale : organisateur uniquement.
    "review_proposals": frozenset({Role.ORGANIZER}),
    # Avancement des tâches et soumission de réalisation : organisateur ou
    # collaborateur responsable.
    "work_actions": frozenset({Role.ORGANIZER, Role.COLLABORATOR}),
}


def resolve_role(request: Request) -> Role:
    """Détermine le rôle de démonstration de la requête courante."""
    raw = request.headers.get(ROLE_HEADER)
    if raw is None or not raw.strip():
        raw = settings.demo_default_role
    try:
        return Role(raw.strip().lower())
    except ValueError as exc:
        allowed = ", ".join(role.value for role in Role)
        raise RoleError(
            f"unknown demo role '{raw.strip()}'; expected one of: {allowed} "
            f"(header {ROLE_HEADER})"
        ) from exc


def require(permission: str) -> Callable[..., object]:
    """Dépendance FastAPI exigeant un droit donné (HTTP 403 sinon)."""
    if permission not in PERMISSIONS:
        raise KeyError(f"unknown permission: {permission}")

    def _checker(request: Request) -> Role:
        role = resolve_role(request)
        if role not in PERMISSIONS[permission]:
            allowed = ", ".join(sorted(r.value for r in PERMISSIONS[permission]))
            raise ForbiddenError(
                f"role '{role.value}' is not allowed to {permission.replace('_', ' ')} "
                f"(allowed: {allowed}) — demo roles only, not production auth"
            )
        return role

    return _checker


def require_roles(*roles: Role) -> Callable[..., object]:
    """Dépendance FastAPI exigeant explicitement l'un des rôles donnés."""
    allowed: Iterable[Role] = roles

    def _checker(request: Request) -> Role:
        role = resolve_role(request)
        if role not in set(allowed):
            names = ", ".join(sorted(r.value for r in allowed))
            raise ForbiddenError(
                f"role '{role.value}' is not allowed here (allowed: {names}) "
                f"— demo roles only, not production auth"
            )
        return role

    return _checker


READ_DEPENDENCY = Depends(require("read"))
REVIEW_DEPENDENCY = Depends(require("review_proposals"))
WORK_DEPENDENCY = Depends(require("work_actions"))
