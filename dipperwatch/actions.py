"""What the dashboard can ask for. Each action takes the request body as a dict."""
import sqlite3
import time

from . import sources
from .alerts import add_alert, run_alerts
from .config import KINDS
from .notify import notify
from .sources import WatchError
from .storage import db
from .watcher import check_items, record_lock


def api_add(body):
    kind = body.get("kind")
    if kind not in KINDS:
        raise WatchError("Choose stock, crypto or product")
    query = sources.normalize(kind, str(body.get("query", "")))
    with db() as con:
        if con.execute("SELECT 1 FROM items WHERE kind=? AND query=?", (kind, query)).fetchone():
            raise WatchError("That is already on your list")
    quote = sources.get_quote(kind, query)
    try:
        history = sources.get_history(kind, query)
    except Exception:
        history = []  # the chart simply starts today
    now = time.time()
    try:
        with db() as con:
            item_id = con.execute(
                "INSERT INTO items(kind,query,name,currency,price,previous,in_stock,checked) VALUES(?,?,?,?,?,?,?,?)",
                (kind, query, quote.name, quote.currency, quote.price, quote.previous, quote.in_stock, now)).lastrowid
            con.executemany("INSERT INTO points VALUES(?,?,?)",
                            [(item_id, t, p) for t, p in history if t < now - 60])
            if quote.price is not None:
                con.execute("INSERT INTO points VALUES(?,?,?)", (item_id, now, quote.price))
    except sqlite3.IntegrityError as e:
        raise WatchError("That is already on your list") from e
    return {"id": item_id}


def api_alert(body):
    with record_lock, db() as con:
        add_alert(con, body.get("id"), body.get("type"), body.get("target"))
        messages = run_alerts(con, body.get("id"))
    notify(messages)
    return {"fired": bool(messages)}


def delete_from(table):
    def run(body):
        with db() as con:
            con.execute(f"DELETE FROM {table} WHERE id=?", (body.get("id"),))
        return {}
    return run


def api_check(_body):
    check_items(only_due=False)
    return {}


POSTS = {"/api/add": api_add, "/api/alert": api_alert, "/api/check": api_check,
         "/api/delete": delete_from("items"), "/api/alert/delete": delete_from("alerts")}
