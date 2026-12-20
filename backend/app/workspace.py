"""Private per-browser demo snapshots. Only the server can load SQLite bytes."""
from __future__ import annotations

import gzip
import hashlib
import os
import re
from functools import lru_cache

import httpx
from anyio import from_thread
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from .config import settings
from .database import Base, SessionLocal
from .errors import DomainError
from .events import dispatch_saved
from .seed import seed_demo_if_needed


class Conflict(Exception):
    pass


def memory_engine():
    return create_engine("sqlite://", poolclass=StaticPool,
                         connect_args={"check_same_thread": False})


class PrivateStore:
    """Vercel Blob v13. Bypass edge caching and require conditional replacements."""

    def __init__(self):
        self.store = os.environ["M2A_STORE_ID"]
        self.headers = {
            "Authorization": "Bearer " + os.environ["BLOB_READ_WRITE_TOKEN"],
            "x-vercel-blob-store-id": self.store,
        }

    async def read(self, client, key):
        host = self.store.removeprefix("store_").lower()
        url = f"https://{host}.private.blob.vercel-storage.com/{key}?cache=0"
        response = await client.get(url, headers={**self.headers, "Accept-Encoding": "identity"})
        if response.status_code == 404:
            return None, None
        response.raise_for_status()
        # Only strong version identifiers are valid for conditional writes.
        tag = response.headers["etag"]
        if not tag or tag.startswith("W/"):
            raise OSError("Missing strong ETag")
        return gzip.decompress(response.content), tag

    async def save(self, client, key, data, etag):
        headers = {
            **self.headers, "x-api-version": "13", "x-vercel-blob-access": "private",
            "x-add-random-suffix": "0", "x-allow-overwrite": "1" if etag else "0",
            "x-content-type": "application/octet-stream",
        }
        if etag:
            headers["x-if-match"] = etag
        response = await client.put("https://vercel.com/api/blob", params={"pathname": key},
                                    content=gzip.compress(data, mtime=0), headers=headers)
        if response.status_code in (409, 412) or (
            response.status_code == 400 and "already exists" in response.text.lower()
        ):
            raise Conflict
        response.raise_for_status()
        return response.json()["etag"]


@lru_cache(maxsize=1)
def new_snapshot():
    engine = memory_engine()
    try:
        Base.metadata.create_all(engine)
        with Session(engine, expire_on_commit=False, autoflush=False) as session:
            if settings.seed_demo_data and not seed_demo_if_needed(session):
                raise RuntimeError("Seed failed")
        with engine.connect() as conn:
            return conn.connection.driver_connection.serialize()
    finally:
        engine.dispose()


async def initial_data(store, client):
    # Share immutable example IDs across cold starts. Never write visitor data here.
    key = "templates/demo-v1.gz" if settings.seed_demo_data else "templates/empty-v1.gz"
    data, _ = await store.read(client, key)
    if data is None:
        data = new_snapshot()
        try:
            await store.save(client, key, data, None)
        except Conflict:
            data, _ = await store.read(client, key)
            if data is None:
                raise
    return data


async def workspace_request(request, call_next):
    if not request.url.path.startswith("/api/") or request.url.path == "/api/notifications/config":
        return await call_next(request)
    identifier = request.headers.get("x-workspace", "")
    if identifier and not re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", identifier
    ):
        return JSONResponse({"detail": "Invalid workspace"}, 400)
    writing = request.method not in {"GET", "HEAD", "OPTIONS"}
    if writing and not identifier:
        return JSONResponse({"detail": "X-Workspace required"}, 400)
    engine = memory_engine()
    try:
        store = PrivateStore()
        async with httpx.AsyncClient(timeout=10) as client:
            key = "workspaces/" + hashlib.sha256(identifier.encode()).hexdigest() + ".gz"
            data, etag = await store.read(client, key) if identifier else (None, None)
            if data is None:
                data = await initial_data(store, client)
            with engine.connect() as conn:
                raw = conn.connection.driver_connection
                raw.deserialize(data)
                raw.execute("PRAGMA foreign_keys=ON")

            async def reserve_notification():
                # Claim the idempotency key in durable storage before contacting n8n.
                nonlocal etag
                snapshot = raw.serialize()
                if len(snapshot) > 4 * 1024 * 1024:
                    raise DomainError(413, "Limite de la démo atteinte")
                try:
                    etag = await store.save(client, key, snapshot, etag)
                except Conflict:
                    raise DomainError(409, "Modification simultanée. Rechargez puis réessayez.")
                except (httpx.HTTPError, KeyError, OSError, ValueError):
                    raise DomainError(503, "Stockage temporairement indisponible")

            outgoing = []
            with SessionLocal(bind=engine) as session:
                session.info["outgoing"] = outgoing
                session.info["reserve_notification"] = lambda: from_thread.run(reserve_notification)
                request.state.session = session
                response = await call_next(request)
            if writing and response.status_code < 300 and raw.total_changes:
                updated = raw.serialize()
                if len(updated) > 4 * 1024 * 1024:
                    return JSONResponse({"detail": "Limite de la démo atteinte"}, 413)
                await store.save(client, key, updated, etag)
                if outgoing:
                    response.headers["X-M2A-Delivery"] = await dispatch_saved(client, outgoing)
            response.headers["Cache-Control"] = "private, no-store"
            return response
    except Conflict:
        return JSONResponse({"detail": "Modification simultanée. Rechargez puis réessayez."}, 409)
    except (httpx.HTTPError, KeyError, OSError) as exc:
        status = exc.response.status_code if isinstance(exc, httpx.HTTPStatusError) else None
        print("Storage unavailable", type(exc).__name__, status)
        return JSONResponse({"detail": "Stockage temporairement indisponible"}, 503)
    finally:
        engine.dispose()
