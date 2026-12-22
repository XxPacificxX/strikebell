"""Decide when an alert fires. Each alert fires once, then waits to be re-armed."""
import time

from .sources import WatchError, parse_price

REARM = 0.005  # price must move back 0.5% past the target before an alert can repeat


def money(value, currency):
    digits = 2 if value >= 1 else 6
    return f"{value:,.{digits}f} {currency}"


def evaluate(alert, price, in_stock):
    """Return (fires_now, armed_afterwards)."""
    kind, target, armed = alert["type"], alert["target"], bool(alert["armed"])
    if kind == "restock":
        if in_stock is None:
            return False, armed
        return (armed and in_stock), not in_stock
    if price is None:
        return False, armed
    hit = price <= target if kind == "below" else price >= target
    if hit:
        return armed, False
    away = price > target * (1 + REARM) if kind == "below" else price < target * (1 - REARM)
    return False, armed or away


def run_alerts(con, item_id):
    item = con.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
    stock = None if item["in_stock"] is None else bool(item["in_stock"])
    messages = []
    for a in con.execute("SELECT * FROM alerts WHERE item_id=?", (item_id,)).fetchall():
        fires, armed = evaluate(a, item["price"], stock)
        con.execute("UPDATE alerts SET armed=? WHERE id=?", (armed, a["id"]))
        if not fires:
            continue
        if a["type"] == "restock":
            msg = f"{item['name']} is back in stock"
            if item["price"]:
                msg += f" at {money(item['price'], item['currency'])}"
        else:
            way = "down" if a["type"] == "below" else "up"
            msg = (f"{item['name']} is {way} to {money(item['price'], item['currency'])} "
                   f"(your target: {money(a['target'], item['currency'])})")
        con.execute("INSERT INTO events(item_id,t,message) VALUES(?,?,?)", (item_id, time.time(), msg))
        messages.append(msg)
    return messages


def add_alert(con, item_id, kind, target):
    item = con.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
    if not item:
        raise WatchError("That item is no longer on your list")
    armed = True
    if kind == "restock":
        if item["kind"] != "product":
            raise WatchError("Restock alerts only work for products")
        if item["in_stock"] is None:
            raise WatchError("This page does not publish its stock status, so a restock alert would never fire")
        target, armed = None, not item["in_stock"]
    elif kind in ("below", "above"):
        target = parse_price(target)
        if not target:
            raise WatchError("Enter a target price above zero")
        if item["price"] is None:
            raise WatchError("This item has no price to compare against yet")
    else:
        raise WatchError("Unknown alert type")
    con.execute("INSERT INTO alerts(item_id,type,target,armed) VALUES(?,?,?,?)", (item_id, kind, target, armed))
