from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import workspace
from app.config import settings
from app.main import app
from helpers import approve, create_meeting, extract_proposals, set_status


def test_serverless_snapshots(monkeypatch):
    snapshots = {}

    class MemoryStore:
        async def read(self, client, key):
            return snapshots.get(key, (None, None))

        async def save(self, client, key, data, etag):
            if etag != snapshots.get(key, (None, None))[1]:
                raise workspace.Conflict
            snapshots[key] = data, str(uuid4())
            return snapshots[key][1]

    monkeypatch.setattr(settings, "serverless", True)
    monkeypatch.setattr(settings, "stt_provider", "none")
    monkeypatch.setattr(workspace, "PrivateStore", MemoryStore)
    wrapped = FastAPI()
    wrapped.middleware("http")(workspace.workspace_request)
    wrapped.mount("/", app)
    with TestClient(wrapped) as client:
        assert create_meeting(client).status_code == 400
        client.headers["X-Workspace"] = str(uuid4())
        meeting = create_meeting(client).json()["id"]
        path = f"/api/meetings/{meeting}"
        assert client.get(path).json()["id"] == meeting
        assert client.get(path, headers={"X-Workspace": str(uuid4())}).status_code == 404
        live = client.post(path + "/live/start", json={"mic_consent": False})
        assert live.status_code == 200
        assert not live.json()["session"]["mic_consent"]
        assert client.post(path + "/live/audio?client_id=test").status_code == 503

        roster = path + "/participants"
        sara = client.get(roster).json()["items"][0]["id"]
        assert client.get(roster).json()["items"][0]["id"] == sara
        assert client.patch(roster + "/" + sara, json={"email": "qa@example.invalid"}).status_code == 200

        from app import notifications
        import json

        monkeypatch.setattr(settings, "n8n_webhook_url", "https://example.invalid/event")
        monkeypatch.setattr(settings, "n8n_notify_webhook_url", "https://example.invalid/notify")
        monkeypatch.setattr(settings, "n8n_webhook_token", "test-only")
        sent = []

        async def dispatch(client, outgoing):
            sent.extend(outgoing)
            return "action.created=ok"

        monkeypatch.setattr(workspace, "dispatch_saved", dispatch)
        proposal = extract_proposals(client, meeting)[0]
        response = approve(client, proposal["id"], assignee="Sara")
        assert response.headers["X-M2A-Delivery"] == "action.created=ok"
        assert len(sent) == 1
        assert approve(client, proposal["id"]).status_code == 409

        calls = []

        def post(url, payload, headers, timeout):
            calls.append(payload)
            assert headers["X-M2A-Webhook-Token"] == "test-only"
            return 200, json.dumps({"ok": True, "simulated": True, "email_sent": False,
                                    "idempotency_key": payload["idempotency_key"]})

        monkeypatch.setattr(notifications._transport, "post", post)
        for duplicate in (False, True):
            result = client.post(path + "/notifications/send", json={"confirm": True}).json()
            assert result["results"][0]["status"] == "simulated"
            assert result["results"][0]["duplicate"] is duplicate
        assert len(calls) == 1

        async def conflict(*args):
            raise workspace.Conflict

        monkeypatch.setattr(MemoryStore, "save", conflict)
        assert set_status(client, response.json()["id"], "BLOCKED").status_code == 409
        assert len(sent) == 1
        assert create_meeting(client).status_code == 409
        assert len(client.get("/api/meetings").json()["items"]) == 1


def test_private_blob_version(monkeypatch):
    import asyncio
    import gzip
    import httpx

    monkeypatch.setenv("M2A_STORE_ID", "store_test")
    monkeypatch.setenv("BLOB_READ_WRITE_TOKEN", "test-only")
    store = workspace.PrivateStore()

    def respond(request):
        if request.method == "GET":
            assert request.headers["accept-encoding"] == "identity"
            assert request.url.params["cache"] == "0"
            return httpx.Response(200, content=gzip.compress(b"data"), headers={"etag": '"abc"'})
        assert request.headers["x-if-match"] == '"abc"'
        assert request.headers["x-vercel-blob-access"] == "private"
        return httpx.Response(412)

    async def run():
        import pytest

        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            data, tag = await store.read(client, "test")
            assert data == b"data"
            with pytest.raises(workspace.Conflict):
                await store.save(client, "test", data, tag)

    asyncio.run(run())


def test_serverless_dispatch_checks_ack_and_masks_errors(monkeypatch, caplog):
    import asyncio
    import httpx

    from app import events
    from app.config import Settings

    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("N8N_INSTANCE_URL", "https://untrusted.example")
    monkeypatch.setenv("N8N_WEBHOOK_TOKEN", "test-only")
    monkeypatch.setenv("NOTIFICATIONS_MODE", "real_email")
    assert Settings().n8n_webhook_url is None
    monkeypatch.setenv("N8N_INSTANCE_URL", "https://siham-alyassoul2004.app.n8n.cloud")
    config = Settings()
    assert config.notifications_mode == "simulation_only"
    monkeypatch.setattr(events, "settings", config)
    payload = events.build_payload("action.blocked", meeting_id="meeting", action_id="action",
                                   title="QA", assignee="Sara", due_date=None)

    def respond(request):
        assert request.headers["X-M2A-Webhook-Token"] == "test-only"
        if request.url.path.endswith("reminder"):
            return httpx.Response(200, json={"status": "ok", "email_sent": False, "reminders_count": 1})
        return httpx.Response(403, text="test-only")

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            result = await events.dispatch_saved(client, [payload])
            assert result == "action.blocked=failed, reminder=ok"

    asyncio.run(run())
    assert "test-only" not in caplog.text
    assert "403" in caplog.text
