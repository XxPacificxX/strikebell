"""Stocks from Yahoo Finance. Crypto from Coinbase, with Yahoo as the fallback."""
import urllib.parse

from .base import Quote, WatchError, fetch_json

# Yahoo quotes some markets in 1/100ths of the currency.
MINOR_UNITS = {"GBp": "GBP", "GBX": "GBP", "ZAc": "ZAR", "ILA": "ILS"}


# ---------- stocks ----------

def _yahoo(symbol, rng):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           f"{urllib.parse.quote(symbol, safe='')}?interval=1d&range={rng}")
    try:
        return fetch_json(url)["chart"]["result"][0]
    except (KeyError, TypeError, IndexError) as e:
        raise WatchError(f"No data for {symbol}") from e


def _unit(meta):
    cur = meta.get("currency") or "USD"
    return (MINOR_UNITS[cur], 100) if cur in MINOR_UNITS else (cur, 1)


def stock_quote(symbol):
    meta = _yahoo(symbol, "1d")["meta"]
    price = meta.get("regularMarketPrice")
    if price is None:
        raise WatchError(f"No current price for {symbol}")
    cur, div = _unit(meta)
    prev = meta.get("chartPreviousClose")
    return Quote(meta.get("longName") or meta.get("shortName") or symbol,
                 price / div, cur, previous=prev / div if prev else None)


def stock_history(symbol):
    res = _yahoo(symbol, "3mo")
    _, div = _unit(res["meta"])
    closes = res["indicators"]["quote"][0].get("close") or []
    return [(t, c / div) for t, c in zip(res.get("timestamp") or [], closes) if c is not None]


# ---------- crypto ----------

def crypto_quote(symbol):
    try:
        d = fetch_json(f"https://api.exchange.coinbase.com/products/{symbol}-USD/stats")
        return Quote(f"{symbol} / USD", float(d["last"]), "USD", previous=float(d["open"]))
    except (WatchError, KeyError, TypeError, ValueError):
        q = stock_quote(f"{symbol}-USD")  # coins Coinbase does not list
        return q


def crypto_history(symbol):
    try:
        rows = fetch_json(f"https://api.exchange.coinbase.com/products/{symbol}-USD/candles?granularity=86400")
        # Each candle is stamped at its start; its close belongs a day later.
        return sorted((r[0] + 86400, float(r[4])) for r in rows[1:91])
    except (WatchError, KeyError, TypeError, IndexError, ValueError):
        return stock_history(f"{symbol}-USD")
