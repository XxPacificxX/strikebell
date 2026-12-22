"""SQLite storage and the read queries behind the dashboard."""
import sqlite3
import time
from contextlib import contextmanager

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS items(
  id INTEGER PRIMARY KEY, kind TEXT NOT NULL, query TEXT NOT NULL, name TEXT NOT NULL,
  currency TEXT NOT NULL, price REAL, previous REAL, in_stock INTEGER,
  checked REAL NOT NULL, error TEXT, UNIQUE(kind, query));
CREATE TABLE IF NOT EXISTS points(
  item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE, t REAL NOT NULL, price REAL NOT NULL);
CREATE INDEX IF NOT EXISTS points_idx ON points(item_id, t);
CREATE TABLE IF NOT EXISTS alerts(
  id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
  type TEXT NOT NULL, target REAL, armed INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS events(
  id INTEGER PRIMARY KEY, item_id INTEGER REFERENCES items(id) ON DELETE CASCADE,
  t REAL NOT NULL, message TEXT NOT NULL);
"""


@contextmanager
def db():
    con = sqlite3.connect(config.DB, timeout=15)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    try:
        with con:
            yield con
    finally:
        con.close()


def init():
    config.DB.parent.mkdir(parents=True, exist_ok=True)
    with db() as con:
        con.executescript(SCHEMA)


def thin(rows, limit):
    pts = [[r["t"], r["price"]] for r in rows]
    if len(pts) <= limit:
        return pts
    step = (len(pts) - 1) / (limit - 1)
    return [pts[round(i * step)] for i in range(limit)]


def state():
    with db() as con:
        items = []
        for r in con.execute("SELECT * FROM items ORDER BY id DESC"):
            item = dict(r)
            pts = con.execute("SELECT t,price FROM points WHERE item_id=? AND t>? ORDER BY t",
                              (r["id"], time.time() - 30 * 86400)).fetchall()
            item["spark"] = thin(pts, 60)
            if r["kind"] == "product":
                first = con.execute("SELECT price FROM points WHERE item_id=? ORDER BY t LIMIT 1", (r["id"],)).fetchone()
                item["previous"] = first["price"] if first else None
            item["alerts"] = [dict(a) for a in con.execute("SELECT * FROM alerts WHERE item_id=?", (r["id"],))]
            items.append(item)
        events = [dict(e) for e in con.execute("SELECT * FROM events ORDER BY id DESC LIMIT 20")]
    return {"items": items, "events": events}


def history(item_id, days):
    with db() as con:
        return thin(con.execute("SELECT t,price FROM points WHERE item_id=? AND t>? ORDER BY t",
                                (item_id, time.time() - days * 86400)).fetchall(), 400)
