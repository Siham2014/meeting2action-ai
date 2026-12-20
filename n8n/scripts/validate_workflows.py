"""Local validation for MEETING2ACTION AI n8n workflows and webhook payloads.

Verifies JSON syntax, n8n workflow graph integrity, required nodes/routes,
absence of external email dispatch or secrets, and alignment with
docs/API_CONTRACT.md.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS_DIR = ROOT / "workflows"
EXAMPLES_DIR = ROOT / "examples"

ALLOWED_EVENT_TYPES = (
    "action.created",
    "action.submitted",
    "action.approved",
    "action.blocked",
)
ALLOWED_ACTION_STATUSES = {
    "TODO",
    "IN_PROGRESS",
    "BLOCKED",
    "IN_REVIEW",
    "APPROVED",
}
FORBIDDEN_NODE_SUBSTRINGS = (
    "emailsend",
    "gmail",
    "smtp",
    "sendgrid",
    "mailgun",
    "slack",
    "teams",
)
SECRET_PATTERNS = (
    re.compile(r"n8n_api_[A-Za-z0-9_-]{12,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9._-]{16,}"),
    re.compile(r"sk-[A-Za-z0-9]{16,}"),
)


def assert_no_secrets(text: str, source: Path) -> None:
    """Reject accidental tokens or API keys in tracked files."""
    for pattern in SECRET_PATTERNS:
        if pattern.search(text):
            raise AssertionError(f"Secret-like token found in {source}")


def validate_workflow_file(path: Path) -> dict:
    """Validate an n8n workflow JSON export for importability and safety."""
    raw = path.read_text(encoding="utf-8")
    assert_no_secrets(raw, path)
    data = json.loads(raw)

    for required_key in ("name", "nodes", "connections", "settings"):
        if required_key not in data:
            raise AssertionError(f"{path.name}: missing top-level key '{required_key}'")

    nodes = data["nodes"]
    if not isinstance(nodes, list) or not nodes:
        raise AssertionError(f"{path.name}: 'nodes' must be a non-empty list")

    node_ids: set[str] = set()
    node_names: set[str] = set()
    has_respond_node = False
    webhook_modes: list[str] = []

    for node in nodes:
        for key in ("id", "name", "type", "typeVersion", "position", "parameters"):
            if key not in node:
                raise AssertionError(f"{path.name}: node missing '{key}': {node}")

        if node["id"] in node_ids:
            raise AssertionError(f"{path.name}: duplicate node id '{node['id']}'")
        if node["name"] in node_names:
            raise AssertionError(f"{path.name}: duplicate node name '{node['name']}'")

        node_ids.add(node["id"])
        node_names.add(node["name"])

        node_type_lower = node["type"].lower()
        for forbidden in FORBIDDEN_NODE_SUBSTRINGS:
            if forbidden in node_type_lower and not node.get("disabled", False):
                raise AssertionError(
                    f"{path.name}: active external notification node forbidden by default: {node['type']}"
                )

        if node.get("credentials"):
            raise AssertionError(
                f"{path.name}: node '{node['name']}' must not reference remote credentials"
            )

        if node["type"] == "n8n-nodes-base.respondToWebhook":
            has_respond_node = True
        if node["type"] == "n8n-nodes-base.webhook":
            if node["parameters"].get("authentication") != "headerAuth":
                raise AssertionError(f"{path.name}: Header Auth required")
            webhook_modes.append(node["parameters"].get("responseMode", ""))

    if has_respond_node and any(mode != "responseNode" for mode in webhook_modes):
        raise AssertionError(
            f"{path.name}: webhook must set responseMode='responseNode' when Respond to Webhook is used"
        )

    connections = data["connections"]
    if not isinstance(connections, dict):
        raise AssertionError(f"{path.name}: 'connections' must be an object")

    for source_name, outputs in connections.items():
        if source_name not in node_names:
            raise AssertionError(f"{path.name}: connection source '{source_name}' does not exist")
        for output_type, branches in outputs.items():
            if output_type != "main":
                continue
            for branch in branches:
                for edge in branch:
                    target = edge.get("node")
                    if target not in node_names:
                        raise AssertionError(
                            f"{path.name}: connection target '{target}' from '{source_name}' does not exist"
                        )

    return data


def verify_action_event_structure(wf: dict, expected_name: str = "M2A_ACTION_EVENT") -> None:
    """Verify M2A_ACTION_EVENT (or DEMO) nodes, switch routes, and HTTP status codes."""
    if wf.get("name") != expected_name:
        raise AssertionError(f"Expected workflow name {expected_name}, got {wf.get('name')}")

    nodes_by_name = {n["name"]: n for n in wf["nodes"]}
    required_nodes = (
        "Webhook Action Event",
        "Validate Required Fields",
        "Build Validation Error",
        "Respond 400 Validation Error",
        "Route Event Type",
        "Edit Fields - Created",
        "Edit Fields - Submitted",
        "Edit Fields - Approved",
        "Edit Fields - Blocked",
        "Build Unknown Event Error",
        "Respond 400 Unknown Event",
        "Simulated Audit Log",
        "Respond 200 Success",
    )
    for name in required_nodes:
        if name not in nodes_by_name:
            raise AssertionError(f"M2A_ACTION_EVENT missing required node: {name}")

    switch_node = nodes_by_name["Route Event Type"]
    rules = switch_node["parameters"]["rules"]["values"]
    configured_events = [r.get("outputKey") for r in rules]
    if tuple(configured_events) != ALLOWED_EVENT_TYPES:
        raise AssertionError(
            f"Switch routes mismatch: expected {ALLOWED_EVENT_TYPES}, got {configured_events}"
        )
    if switch_node["parameters"]["options"].get("fallbackOutput") != "extra":
        raise AssertionError("Switch fallbackOutput must be 'extra'")

    assert nodes_by_name["Respond 200 Success"]["parameters"]["options"]["responseCode"] == 200
    assert nodes_by_name["Respond 400 Validation Error"]["parameters"]["options"]["responseCode"] == 400
    assert nodes_by_name["Respond 400 Unknown Event"]["parameters"]["options"]["responseCode"] == 400


def verify_action_event_demo_structure(wf: dict) -> None:
    """Verify M2A_ACTION_EVENT_DEMO structure, dedicated path, and Header Auth."""
    verify_action_event_structure(wf, expected_name="M2A_ACTION_EVENT_DEMO")
    nodes_by_name = {n["name"]: n for n in wf["nodes"]}
    webhook_params = nodes_by_name["Webhook Action Event"]["parameters"]
    if webhook_params.get("path") != "m2a-action-event-demo":
        raise AssertionError(
            f"Demo webhook path must be 'm2a-action-event-demo', got {webhook_params.get('path')!r}"
        )
    if webhook_params.get("authentication") != "headerAuth":
        raise AssertionError(
            f"Demo webhook must require 'headerAuth', got {webhook_params.get('authentication')!r}"
        )


def verify_reminder_structure(wf: dict) -> None:
    """Verify M2A_ACTION_REMINDER nodes and HTTP status codes."""
    if wf.get("name") != "M2A_ACTION_REMINDER":
        raise AssertionError(f"Expected workflow name M2A_ACTION_REMINDER, got {wf.get('name')}")

    nodes_by_name = {n["name"]: n for n in wf["nodes"]}
    for name in (
        "Webhook Reminder Batch",
        "Evaluate Action Reminders",
        "If Valid Batch",
        "Respond 200 Reminders Simulated",
        "Respond 400 Invalid Batch",
    ):
        if name not in nodes_by_name:
            raise AssertionError(f"M2A_ACTION_REMINDER missing required node: {name}")

    assert nodes_by_name["Respond 200 Reminders Simulated"]["parameters"]["options"]["responseCode"] == 200
    assert nodes_by_name["Respond 400 Invalid Batch"]["parameters"]["options"]["responseCode"] == 400


def simulate_action_event(payload: dict) -> tuple[int, dict]:
    """Mirror M2A_ACTION_EVENT validation and switch routing rules."""
    event_type = str(payload.get("event_type") or "").strip()
    action_id = str(payload.get("action_id") or "").strip()
    assignee = str(payload.get("assignee") or "").strip()

    if not event_type or not action_id or not assignee:
        return 400, {"status": "error", "error": "MISSING_REQUIRED_FIELDS"}

    if event_type not in ALLOWED_EVENT_TYPES:
        return 400, {"status": "error", "error": "UNSUPPORTED_EVENT_TYPE"}

    return 200, {
        "status": "ok",
        "event_type": event_type,
        "action_id": action_id,
        "assignee": assignee,
        "simulated_dispatch": True,
        "email_sent": False,
    }


def simulate_reminder_batch(payload: dict) -> tuple[int, dict]:
    """Mirror M2A_ACTION_REMINDER evaluation logic."""
    items = payload.get("items")
    if not isinstance(items, list):
        return 400, {"status": "error", "error": "INVALID_ITEMS_PAYLOAD"}

    ref_date = str(payload.get("reference_date") or "")[:10]
    reminders = []
    for action in items:
        status = str(action.get("status") or "").upper()
        if status == "APPROVED":
            continue
        due_date = str(action.get("due_date") or "")[:10] or None
        reason = None
        if status == "BLOCKED":
            reason = "BLOCKED_ACTION"
        elif status == "IN_REVIEW":
            reason = "PENDING_ORGANIZER_REVIEW"
        elif due_date and due_date < ref_date:
            reason = "OVERDUE_ACTION"
        if reason:
            reminders.append({"action_id": action.get("id"), "reason": reason, "email_sent": False})

    return 200, {"status": "ok", "reminders_count": len(reminders), "reminders": reminders}


def validate_examples() -> None:
    """Validate webhook example payloads against docs/API_CONTRACT.md."""
    event_files = [
        EXAMPLES_DIR / "01_action_approved.json",
        EXAMPLES_DIR / "02_action_blocked.json",
        EXAMPLES_DIR / "03_action_submitted.json",
        EXAMPLES_DIR / "05_action_created.json",
    ]
    seen_types: set[str] = set()

    for path in event_files:
        raw = path.read_text(encoding="utf-8")
        assert_no_secrets(raw, path)
        payload = json.loads(raw)

        for field in ("event_id", "event_type", "occurred_at", "meeting_id", "action_id", "title", "assignee"):
            if not str(payload.get(field) or "").strip():
                raise AssertionError(f"{path.name}: missing contract field '{field}'")

        status_code, result = simulate_action_event(payload)
        if status_code != 200 or result["email_sent"] is not False:
            raise AssertionError(f"{path.name}: simulation failed: {status_code} {result}")
        seen_types.add(payload["event_type"])

    if seen_types != set(ALLOWED_EVENT_TYPES):
        raise AssertionError(f"Examples do not cover all event types: {seen_types}")

    code_missing, _ = simulate_action_event({"event_type": "action.approved", "action_id": "a1"})
    code_unknown, _ = simulate_action_event(
        {"event_type": "action.deleted", "action_id": "a1", "assignee": "Sara"}
    )
    if code_missing != 400 or code_unknown != 400:
        raise AssertionError("Negative event simulation cases must return 400")

    reminder_path = EXAMPLES_DIR / "04_reminder_batch.json"
    reminder_data = json.loads(reminder_path.read_text(encoding="utf-8"))
    items = reminder_data.get("items")
    if not isinstance(items, list) or not items:
        raise AssertionError("04_reminder_batch.json: 'items' must be a non-empty list")
    for item in items:
        if item.get("status") not in ALLOWED_ACTION_STATUSES:
            raise AssertionError(f"04_reminder_batch.json: invalid status {item.get('status')}")

    rem_code, rem_res = simulate_reminder_batch(reminder_data)
    if rem_code != 200 or rem_res["reminders_count"] != 3:
        raise AssertionError(f"Expected 3 simulated reminders from 04_reminder_batch.json, got {rem_res}")
    bad_rem_code, _ = simulate_reminder_batch({})
    if bad_rem_code != 400:
        raise AssertionError("Negative reminder batch must return 400")


def main() -> int:
    expected_workflows = {
        WORKFLOWS_DIR / "M2A_ACTION_EVENT.json": verify_action_event_structure,
        WORKFLOWS_DIR / "M2A_ACTION_EVENT_DEMO.json": verify_action_event_demo_structure,
        WORKFLOWS_DIR / "M2A_ACTION_REMINDER.json": verify_reminder_structure,
    }

    loaded_names = []
    for wf_path, verifier in expected_workflows.items():
        if not wf_path.exists():
            raise AssertionError(f"Missing expected workflow file: {wf_path}")
        wf = validate_workflow_file(wf_path)
        verifier(wf)
        loaded_names.append(f"{wf['name']} ({wf_path.name}, {len(wf['nodes'])} nodes)")

    env_example = ROOT / ".env.example"
    if not env_example.exists():
        raise AssertionError("Missing n8n/.env.example")
    assert_no_secrets(env_example.read_text(encoding="utf-8"), env_example)

    validate_examples()

    print("Validated workflows:")
    for item in loaded_names:
        print(f"  - {item}")
    print("Validated .env.example, webhook examples (4/4 event types + reminder batch), and routing simulations: PASS")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f"VALIDATION ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
