"""Fetch prices on a schedule, store them and run the alerts."""
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

from . import sources
from .alerts import run_alerts
from .config import INTERVAL
from .notify import notify
from .sources import WatchError
from .storage import db

record_lock = threading.Lock()  # one writer at a time, so an alert cannot fire twice


def record(item_id, quote):
    now = time.time()
    with record_lock, db() as con:
        if not con.execute("SELECT 1 FROM items WHERE id=?", (item_id,)).fetchone():
            return  # removed while we were fetching
        con.execute("UPDATE items SET price=coalesce(?,price), previous=?, in_stock=?, checked=?, error=NULL"
                    " WHERE id=?", (quote.price, quote.previous, quote.in_stock, now, item_id))
        if quote.price is not None:
            last = con.execute("SELECT t,price FROM points WHERE item_id=? ORDER BY t DESC LIMIT 1",
                               (item_id,)).fetchone()
            if not last or last["price"] != quote.price or now - last["t"] > 3600:
                con.execute("INSERT INTO points VALUES(?,?,?)", (item_id, now, quote.price))
        messages = run_alerts(con, item_id)
    notify(messages)


def check(item):
    try:
        record(item["id"], sources.get_quote(item["kind"], item["query"]))
    except Exception as e:  # one bad page must not stop the others
        if not isinstance(e, WatchError):
            traceback.print_exc()
        text = str(e) if isinstance(e, WatchError) else "The page could not be read"
        with db() as con:
            con.execute("UPDATE items SET error=?, checked=? WHERE id=?", (text, time.time(), item["id"]))


def check_items(only_due):
    with db() as con:
        items = con.execute("SELECT * FROM items").fetchall()
    now = time.time()
    due = [i for i in items if not only_due or now - i["checked"] >= INTERVAL[i["kind"]]]
    if due:
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(check, due))


def watch_forever():
    while True:
        try:
            check_items(only_due=True)
        except Exception:
            traceback.print_exc()
        time.sleep(15)
