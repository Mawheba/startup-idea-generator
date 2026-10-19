"""SQLite history. NOTE: free hosts (e.g. Streamlit Community Cloud) have a temporary disk, so history can reset."""
import json
import os
import sqlite3
from datetime import datetime, timezone

DB_PATH = os.getenv("DB_PATH", "startup_ideas.db")


def _conn():
    c = sqlite3.connect(DB_PATH)
    c.execute("""CREATE TABLE IF NOT EXISTS analyses (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, idea TEXT, budget_inr INTEGER,
        state TEXT, city TEXT, category TEXT, score INTEGER, sections_json TEXT)""")
    return c


def save_analysis(result: dict) -> int:
    ctx = result["ctx"]
    with _conn() as c:
        cur = c.execute("INSERT INTO analyses (created_at, idea, budget_inr, state, city, category, score, sections_json)"
                        " VALUES (?,?,?,?,?,?,?,?)",
                        (datetime.now(timezone.utc).isoformat(timespec="seconds"), ctx["idea"], ctx["budget"],
                         ctx["state"], ctx["city"], ctx["category"], ctx["score"]["score"],
                         json.dumps(result["sections"], ensure_ascii=False)))
        return cur.lastrowid


def list_recent(limit: int = 10) -> list:
    with _conn() as c:
        rows = c.execute("SELECT id, created_at, idea, budget_inr, score FROM analyses ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [{"id": r[0], "created_at": r[1], "idea": r[2], "budget": r[3], "score": r[4]} for r in rows]
