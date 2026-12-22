"""One entry point for all price sources. To add a source, register it here."""
import re
import urllib.parse

from .base import Quote, WatchError
from .markets import crypto_history, crypto_quote, stock_history, stock_quote
from .products import parse_price, parse_product, product_quote

__all__ = ["Quote", "WatchError", "get_history", "get_quote", "normalize", "parse_price", "parse_product"]


def normalize(kind, query):
    query = query.strip()
    if kind == "product":
        if "://" not in query:
            query = "https://" + query
        parts = urllib.parse.urlsplit(query)
        if parts.scheme not in ("http", "https") or "." not in (parts.hostname or ""):
            raise WatchError("Paste the full link to the product page")
        return urllib.parse.quote(query, safe="%/:=&?~#+!$,;'@()*[]")
    query = query.upper().lstrip("$")
    if kind == "crypto":
        query = re.sub(r"[-/]?USD$", "", query) or query
    if not re.fullmatch(r"[A-Z0-9.^=\-]{1,20}", query):
        example = "BTC" if kind == "crypto" else "AAPL"
        raise WatchError(f"Use the ticker symbol, for example {example}")
    return query


def get_quote(kind, query):
    return {"stock": stock_quote, "crypto": crypto_quote, "product": product_quote}[kind](query)


def get_history(kind, query):
    if kind == "product":
        return []
    return (stock_history if kind == "stock" else crypto_history)(query)
