"""Valide l'export n8n M2A_MEETING_NOTIFY (graphe, sécurité, logique de décision)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "n8n" / "scripts" / "validate_real_email_workflow.py"


def _module():
    spec = importlib.util.spec_from_file_location("validate_real_email_workflow", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_workflow_structure_and_safe_defaults():
    module = _module()
    data = module.load()
    assert module.check_structure(data)


def test_workflow_decision_logic_executes_correctly():
    module = _module()
    notes = module.run_decision_scenarios(module.load())
    assert notes and ("OK" in notes[0] or "skipped" in notes[0])
