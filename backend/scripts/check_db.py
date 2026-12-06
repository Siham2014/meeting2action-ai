"""Contrôle de la base SQLite de démonstration (point 2 du bilan)."""

import sqlite3
from pathlib import Path

p = Path("data/meeting2action.db")
print("DB presente :", p.exists(), f"({p.stat().st_size} octets)" if p.exists() else "")
if not p.exists():
    raise SystemExit(1)

con = sqlite3.connect(p)
tables = [r[0] for r in con.execute("select name from sqlite_master where type='table' order by name")]
print("tables :", tables)
print("integrity_check :", con.execute("pragma integrity_check").fetchone()[0])
print("foreign_key_check :", con.execute("pragma foreign_key_check").fetchall() or "vide")
for t in ("meetings", "proposals", "actions", "history_events"):
    print(f"  {t} : {con.execute(f'select count(*) from {t}').fetchone()[0]} lignes")
seq = con.execute("select count(distinct seq), count(*) from history_events").fetchone()
print("  history_events seq unique :", seq[0] == seq[1], seq)
con.close()
