from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import workspace
from app.config import settings
from app.main import app
from helpers import create_meeting


def test_serverless_snapshots(monkeypatch):
    snapshots = {}

    class MemoryStore:
        async def read(self, client, key):
            return snapshots.get(key, (None, None))

        async def save(self, client, key, data, etag):
            if etag != snapshots.get(key, (None, None))[1]:
                raise workspace.Conflict
            snapshots[key] = data, str(uuid4())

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

        async def conflict(*args):
            raise workspace.Conflict

        monkeypatch.setattr(MemoryStore, "save", conflict)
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
