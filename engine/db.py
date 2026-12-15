"""SQLite-Datenbank + Audit-Log. Jede Aktion des Systems wird protokolliert."""
import sqlite3, json, datetime
from .config import ROOT

DB_PATH = ROOT / "data" / "engine.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS product(
  id INTEGER PRIMARY KEY, kind TEXT, title TEXT, theme TEXT, status TEXT,
  pages INTEGER, price REAL, est_profit REAL, folder TEXT, qa TEXT,
  created TEXT, is_test INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS sale(
  id INTEGER PRIMARY KEY, product_id INTEGER, platform TEXT, revenue REAL,
  profit REAL, ts TEXT, is_test INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS audit(
  id INTEGER PRIMARY KEY, ts TEXT, actor TEXT, action TEXT, detail TEXT);
"""

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")

def connect(path=None):
    p = path or DB_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(p)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con

def log(con, action, detail="", actor="system"):
    con.execute("INSERT INTO audit(ts,actor,action,detail) VALUES(?,?,?,?)",
                (now(), actor, action, detail if isinstance(detail, str) else json.dumps(detail)))
    con.commit()
