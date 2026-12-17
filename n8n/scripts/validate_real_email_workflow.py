"""Validation locale du workflow M2A_MEETING_NOTIFY (e-mail réel contrôlé).

Vérifie : JSON valide, graphe cohérent, authentification Header Auth,
interrupteurs de sécurité par défaut (envoi réel désactivé, aucun
destinataire autorisé), absence de secret / d'adresse réelle, puis exécute
la logique de décision du nœud « Validate and Plan » avec Node.js (si présent)
sur des scénarios simulés. Aucun appel réseau.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / "workflows-real-email" / "M2A_MEETING_NOTIFY.json"
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")
SAFE_DOMAINS = ("example.invalid", "example.com", "example.org", "example.test", "test.invalid")
SECRET_PATTERNS = (
    re.compile(r"n8n_api_[A-Za-z0-9_-]{12,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9._-]{16,}"),
    re.compile(r"sk-[A-Za-z0-9]{16,}"),
    re.compile(r"(?i)password\"\s*:\s*\"[^\"]+"),
)


def load() -> dict:
    raw = WORKFLOW.read_text(encoding="utf-8")
    for pattern in SECRET_PATTERNS:
        assert not pattern.search(raw), f"secret-like content in {WORKFLOW.name}"
    for match in EMAIL_RE.finditer(raw):
        assert match.group(1).lower().endswith(SAFE_DOMAINS), f"non-placeholder e-mail: {match.group(0)}"
    return json.loads(raw)


def check_structure(data: dict) -> list[str]:
    notes = []
    nodes = {n["name"]: n for n in data["nodes"]}
    assert len(nodes) == len(data["nodes"]), "duplicate node names"
    ids = [n["id"] for n in data["nodes"]]
    assert len(set(ids)) == len(ids), "duplicate node ids"

    webhook = nodes["Webhook Meeting Notify"]
    assert webhook["parameters"]["authentication"] == "headerAuth", "webhook must use Header Auth"
    assert webhook["parameters"]["httpMethod"] == "POST"
    assert webhook["parameters"]["responseMode"] == "responseNode"
    cred = webhook["credentials"]["httpHeaderAuth"]
    assert cred["id"] == "REPLACE_IN_N8N", "credential id must stay a placeholder"

    email = nodes["Send Email (SMTP)"]
    assert email["type"] == "n8n-nodes-base.emailSend"
    assert email["credentials"]["smtp"]["id"] == "REPLACE_IN_N8N"
    assert email["onError"] == "continueErrorOutput" and email["retryOnFail"] is True

    code = nodes["Validate and Plan"]["parameters"]["jsCode"]
    assert re.search(r"const REAL_SEND_ENABLED = false;", code), "real send must default to false"
    assert re.search(r"const TEST_RECIPIENTS = \[\];", code), "recipient allowlist must default to empty"

    for source, outputs in data["connections"].items():
        assert source in nodes, f"connection from unknown node {source}"
        for branch in outputs["main"]:
            for target in branch:
                assert target["node"] in nodes, f"{source} -> unknown {target['node']}"
    reachable, stack = set(), ["Webhook Meeting Notify"]
    while stack:
        name = stack.pop()
        if name in reachable:
            continue
        reachable.add(name)
        for branch in data["connections"].get(name, {}).get("main", []):
            stack.extend(t["node"] for t in branch)
    assert reachable == set(nodes), f"unreachable nodes: {set(nodes) - reachable}"
    notes.append(f"{len(nodes)} nodes, graph reachable, safe defaults confirmed")
    return notes


HARNESS = r"""
const code = require('fs').readFileSync(process.argv[2], 'utf8');
const scenarios = JSON.parse(process.argv[3]);
const results = [];
const store = {};
for (const s of scenarios) {
  const fn = new Function('$input', '$getWorkflowStaticData', code);
  if (s.mark) store.sent = Object.assign(store.sent || {}, { [s.mark]: 'x' });
  const out = fn({ first: () => ({ json: { body: s.body } }) }, () => store);
  results.push(out[0].json);
}
console.log(JSON.stringify(results));
"""


def run_decision_scenarios(data: dict) -> list[str]:
    node = shutil.which("node")
    if not node:
        return ["node not found: decision-logic execution skipped"]
    code = next(n for n in data["nodes"] if n["name"] == "Validate and Plan")["parameters"]["jsCode"]
    base = {
        "event_id": "e1", "idempotency_key": "k-1", "event_type": "meeting.tasks_assigned",
        "mode": "real_email", "simulation_only": False, "meeting_id": "m1",
        "recipient": {"name": "Sara", "email": "Sara.Test@example.invalid"},
        "subject": "S", "body_text": "B", "tasks": [{"title": "t"}],
    }
    allow = ("const TEST_RECIPIENTS = [];", "const TEST_RECIPIENTS = ['sara.test@example.invalid'];")
    enable = ("const REAL_SEND_ENABLED = false;", "const REAL_SEND_ENABLED = true;")
    scenarios = [
        {"body": {**base, "mode": "simulation_only", "simulation_only": True}},   # simulation
        {"body": base},                                                            # real requested, switch off
        {"body": {**base, "recipient": {"name": "X", "email": "bad"}}},            # invalid e-mail
        {"body": {**base, "tasks": []}},                                           # no tasks
        {"body": {**base, "idempotency_key": "dup"}, "mark": "dup"},               # duplicate
    ]
    switch_on_only = code.replace(*enable)                                         # empty allowlist
    fully_enabled = code.replace(*enable).replace(*allow)                          # allowlisted
    outputs = []
    with tempfile.TemporaryDirectory() as tmp:
        files = {name: Path(tmp) / f"{name}.js" for name in ("plain", "switch", "full", "h")}
        files["plain"].write_text(code, encoding="utf-8")
        files["switch"].write_text(switch_on_only, encoding="utf-8")
        files["full"].write_text(fully_enabled, encoding="utf-8")
        files["h"].write_text(HARNESS, encoding="utf-8")

        def run(name, items):
            proc = subprocess.run([node, str(files["h"]), str(files[name]), json.dumps(items)],
                                  capture_output=True, text=True, timeout=30, check=True)
            return json.loads(proc.stdout)

        sim, off, invalid, no_tasks, dup = run("plain", scenarios)
        empty = run("switch", [scenarios[1]])[0]
        full = run("full", [scenarios[1]])[0]
    assert sim["valid"] and not sim["realSend"] and sim["reason"] == "simulation_only"
    assert off["valid"] and not off["realSend"] and "REAL_SEND_ENABLED" in off["reason"]
    assert empty["realSend"] is False
    assert full["realSend"] is True and full["reason"] == "real_email" and full["recipient_email"] == "sara.test@example.invalid"
    assert invalid["valid"] is False and "invalid recipient.email" in invalid["errors"]
    assert no_tasks["valid"] is False
    assert dup["duplicate"] is True and dup["realSend"] is False
    outputs.append("decision logic: 7 scenarios OK (simulation, switch off, empty allowlist, allowed, invalid, no tasks, duplicate)")
    return outputs


def main() -> int:
    data = load()
    for line in check_structure(data) + run_decision_scenarios(data):
        print("  -", line)
    print("M2A_MEETING_NOTIFY validation: PASS")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as exc:
        print(f"FAIL: {exc}")
        sys.exit(1)
