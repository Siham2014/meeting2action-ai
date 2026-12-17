"""Conformité **stricte** à `docs/API_CONTRACT.md`.

Ce fichier lit le contrat du projet et vérifie que le backend lui est
conforme : routes présentes, champs des modèles partagés, énumérations et
corps de requête. Si le contrat évolue, ces tests suivent automatiquement.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from app.main import app

CONTRACT_PATH = Path(__file__).resolve().parents[2] / "docs" / "API_CONTRACT.md"
ROUTE_RE = re.compile(r"`(GET|POST|PATCH|PUT|DELETE)\s+(/api/[^\s`]+)`")
MODEL_RE = re.compile(r"^- `(Proposal|Action|HistoryEvent)`: (.+)$", re.MULTILINE)

# Additions assumées (hors contrat, documentées dans STATUS_BACKEND.md).
DECLARED_EXTRA_ROUTES = {"GET /api/history"}

# Routes temps réel/équipe : déclarées dans un document additif, jamais dans
# le contrat de base (qui reste strict et inchangé).
REALTIME_CONTRACT_PATH = CONTRACT_PATH.with_name("API_CONTRACT_REALTIME.md")
REALTIME_ROUTES = {
    f"{method} {re.sub(r'{[^}]+}', '{}', path)}"
    for method, path in ROUTE_RE.findall(REALTIME_CONTRACT_PATH.read_text(encoding="utf-8"))
}
DECLARED_EXTRA_ROUTES = DECLARED_EXTRA_ROUTES | REALTIME_ROUTES

# Modèle du contrat → schéma OpenAPI du backend.
MODEL_SCHEMA = {
    "Proposal": "ProposalOut",
    "Action": "ActionOut",
    "HistoryEvent": "HistoryEventOut",
}


def _normalize(path: str) -> str:
    """`/api/meetings/{id}` et `/api/meetings/{meeting_id}` sont équivalents."""
    return re.sub(r"\{[^}]+\}", "{}", path)


def _model_fields(contract_text: str, model: str) -> set[str]:
    for match in MODEL_RE.finditer(contract_text):
        if match.group(1) == model:
            return {
                token.split(":", 1)[0].strip().rstrip("?")
                for token in re.findall(r"`([^`]+)`", match.group(2))
            }
    raise AssertionError(f"modèle {model} absent du contrat")


@pytest.fixture(scope="module")
def spec() -> dict:
    return app.openapi()


@pytest.fixture(scope="module")
def contract_text() -> str:
    assert CONTRACT_PATH.is_file(), "docs/API_CONTRACT.md introuvable"
    return CONTRACT_PATH.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def contract_routes(contract_text) -> set[str]:
    return {
        f"{method} {_normalize(path)}" for method, path in ROUTE_RE.findall(contract_text)
    }


@pytest.fixture(scope="module")
def implemented_routes(spec) -> set[str]:
    routes: set[str] = set()
    for path, operations in spec["paths"].items():
        if not path.startswith("/api/"):
            continue  # /docs, /redoc, /openapi.json : hors périmètre du contrat
        for method in operations:
            if method.upper() in {"GET", "POST", "PATCH", "PUT", "DELETE"}:
                routes.add(f"{method.upper()} {_normalize(path)}")
    return routes


def _properties(spec: dict, schema_name: str) -> dict:
    return spec["components"]["schemas"][schema_name]["properties"]


def _required(spec: dict, schema_name: str) -> set[str]:
    return set(spec["components"]["schemas"][schema_name].get("required", []))


def _enum(spec: dict, schema_name: str, field: str) -> set[str]:
    """Valeur d'un champ énumérable, en résolvant les `$ref` OpenAPI."""
    schema = spec["components"]["schemas"][schema_name]["properties"][field]
    if "$ref" in schema:
        target = schema["$ref"].rsplit("/", 1)[-1]
        schema = spec["components"]["schemas"][target]
    values = schema.get("enum")
    assert values, f"{schema_name}.{field} n'expose aucune énumération : {schema}"
    return set(values)


# --------------------------------------------------------------------- routes


def test_every_realtime_route_is_implemented(implemented_routes):
    assert REALTIME_ROUTES, "docs/API_CONTRACT_REALTIME.md ne déclare aucune route"
    missing = REALTIME_ROUTES - implemented_routes
    assert not missing, f"routes temps réel non implémentées : {sorted(missing)}"


def test_contract_detects_the_minimal_surface(contract_routes):
    """Garde-fou : les 14 routes minimales du contrat sont bien détectées."""
    assert len(contract_routes) == 14, sorted(contract_routes)


def test_every_contract_route_is_implemented(contract_routes, implemented_routes):
    missing = contract_routes - implemented_routes
    assert not missing, f"routes du contrat non implémentées : {sorted(missing)}"


def test_no_undeclared_api_route(implemented_routes, contract_routes):
    undeclared = implemented_routes - contract_routes - DECLARED_EXTRA_ROUTES
    assert not undeclared, f"routes /api non prévues par le contrat : {sorted(undeclared)}"


# ------------------------------------------------------------------- modèles


@pytest.mark.parametrize("model", sorted(MODEL_SCHEMA))
def test_shared_model_fields(spec, contract_text, model):
    expected = _model_fields(contract_text, model)
    schema_name = MODEL_SCHEMA[model]
    properties = set(_properties(spec, schema_name))
    missing = expected - properties
    assert not missing, f"champs {model} manquants dans {schema_name} : {sorted(missing)}"


def test_proposal_status_enum(spec):
    assert _enum(spec, "ProposalOut", "status") == {
        "PROPOSED",
        "APPROVED",
        "REJECTED",
    }


def test_action_status_enum(spec):
    assert _enum(spec, "ActionOut", "status") == {
        "TODO",
        "IN_PROGRESS",
        "BLOCKED",
        "IN_REVIEW",
        "APPROVED",
    }


def test_review_decision_enum(spec):
    assert _enum(spec, "ReviewIn", "decision") == {
        "approve",
        "request_changes",
    }


def test_status_endpoint_body_accepts_contract_values(spec):
    """Le body PATCH .../status doit accepter au minimum les 3 valeurs du contrat."""
    values = _enum(spec, "StatusUpdateIn", "status")
    assert {"TODO", "IN_PROGRESS", "BLOCKED"} <= values


# ------------------------------------------------------------ corps de requête


def test_meeting_create_body(spec):
    assert {"title", "transcript", "participants"} <= set(_properties(spec, "MeetingCreate"))
    assert {"title", "transcript"} <= _required(spec, "MeetingCreate")
    # `participants` est accepté absent (défaut []) : écart tolérant documenté.


def test_proposal_patch_editable_fields(spec):
    assert set(_properties(spec, "ProposalPatch")) == {
        "text",
        "assignee",
        "due_date",
        "source_quote",
    }
    assert not _required(spec, "ProposalPatch"), "PATCH doit accepter des champs partiels"


def test_approve_body(spec):
    assert {"reviewer", "assignee", "due_date"} <= set(_properties(spec, "ApproveIn"))
    assert "reviewer" in _required(spec, "ApproveIn")
    # assignee/due_date acceptés nuls → le backend se rabat sur la proposition.


def test_reject_body(spec):
    assert {"reviewer", "reason"} <= set(_properties(spec, "RejectIn"))
    assert {"reviewer", "reason"} <= _required(spec, "RejectIn")


def test_status_body(spec):
    assert {"actor", "status", "comment"} <= set(_properties(spec, "StatusUpdateIn"))
    assert {"actor", "status"} <= _required(spec, "StatusUpdateIn")


def test_submit_body(spec):
    assert {"actor", "proof_link", "comment"} <= set(_properties(spec, "SubmitIn"))
    assert "actor" in _required(spec, "SubmitIn")


def test_review_body(spec):
    assert {"reviewer", "decision", "comment"} <= set(_properties(spec, "ReviewIn"))
    assert {"reviewer", "decision"} <= _required(spec, "ReviewIn")


def test_dashboard_response_fields(spec):
    assert set(_properties(spec, "DashboardOut")) == {
        "total_actions",
        "in_review",
        "blocked",
        "approved",
        "overdue",
    }


def test_health_response_is_exactly_status_ok(spec):
    """Le contrat impose `{ "status": "ok" }` pour /api/health."""
    assert set(_properties(spec, "HealthOut")) == {"status"}
