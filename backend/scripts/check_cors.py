"""Contrôle CORS réel contre le serveur lancé (point 7 du bilan)."""

import sys

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8010"
FRONT = "http://localhost:5173"
ok = True


def check(label: str, condition: bool, detail: str = "") -> None:
    global ok
    ok = ok and condition
    print(f"[{'OK' if condition else 'FAIL'}] {label} :: {detail}")


# 1) Preflight OPTIONS depuis l'origine front
r = httpx.request(
    "OPTIONS",
    f"{BASE}/api/meetings",
    headers={
        "Origin": FRONT,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type,x-demo-role",
    },
)
check("preflight OPTIONS", r.status_code in (200, 204), f"status={r.status_code}")
check(
    "allow-origin = origine front",
    r.headers.get("access-control-allow-origin") == FRONT,
    f"got={r.headers.get('access-control-allow-origin')}",
)
allow_headers = (r.headers.get("access-control-allow-headers") or "").lower()
check(
    "X-Demo-Role autorise en en-tete",
    "x-demo-role" in allow_headers or "*" in allow_headers,
    f"allow-headers={allow_headers}",
)

# 2) Requete simple avec Origin
r = httpx.get(f"{BASE}/api/health", headers={"Origin": FRONT})
check(
    "GET avec Origin -> allow-origin",
    r.headers.get("access-control-allow-origin") == FRONT,
    f"got={r.headers.get('access-control-allow-origin')}",
)

# 3) Origine non configuree : pas d'en-tete (pas de wildcard)
r = httpx.get(f"{BASE}/api/health", headers={"Origin": "http://evil.example"})
check(
    "origine inconnue refusee (pas de wildcard)",
    "access-control-allow-origin" not in r.headers,
    f"got={r.headers.get('access-control-allow-origin')!r}",
)

print("RESULTAT CORS:", "OK" if ok else "ECHEC")
sys.exit(0 if ok else 1)
