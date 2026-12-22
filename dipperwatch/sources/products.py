"""Read the price and stock status that a shop publishes in its product page.

Tried in order: JSON-LD product data, then meta tags, then microdata.
"""
import json
import re
import urllib.parse
from html.parser import HTMLParser

from .base import Quote, WatchError, fetch


def parse_price(value):
    """'$1,299.00', '1.299,00 €' and 19.9 all become floats."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value) if value > 0 else None
    m = re.search(r"\d[\d.,\s]*", str(value).replace("\u00a0", " "))
    if not m:
        return None
    s = re.sub(r"\s", "", m.group()).rstrip(".,")
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        s = s.replace(",", "") if re.fullmatch(r"\d{1,3}(,\d{3})+", s) else s.replace(",", ".")
    try:
        return float(s) or None
    except ValueError:
        return None


def parse_stock(value):
    s = re.sub(r"[^a-z]", "", str(value or "").lower().rsplit("/", 1)[-1])
    if s in ("outofstock", "soldout", "discontinued", "oos", "backorder", "preorder", "presale"):
        return False
    if s in ("instock", "limitedavailability", "onlineonly", "instoreonly", "available"):
        return True
    return None


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ld, self.meta, self.title = [], {}, ""
        self._buf = self._prop = None
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        self._prop = None
        if tag == "script" and "ld+json" in a.get("type", "").lower():
            self._buf = []
        elif tag == "title" and not self.title:
            self._in_title = True
        if tag == "meta":
            key = (a.get("property") or a.get("name") or a.get("itemprop") or "").lower()
            if key and a.get("content"):
                self.meta.setdefault(key, a["content"])
        elif a.get("itemprop"):
            key = a["itemprop"].lower()
            val = a.get("content") or a.get("href")
            if val:
                self.meta.setdefault(key, val)
            elif key == "price":
                self._prop = key

    def handle_endtag(self, tag):
        self._prop = None
        if tag == "script" and self._buf is not None:
            self.ld.append("".join(self._buf))
            self._buf = None
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._buf is not None:
            self._buf.append(data)
        elif self._in_title:
            self.title += data
        elif self._prop and data.strip():
            self.meta.setdefault(self._prop, data.strip())


def _walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from _walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v)


def _is(node, *types):
    t = node.get("@type")
    return any(str(x).rsplit("/", 1)[-1] in types for x in (t if isinstance(t, list) else [t]))


def _from_ld(blocks):
    for raw in blocks:
        try:
            data = json.loads(raw.strip(), strict=False)
        except json.JSONDecodeError:
            continue
        for node in _walk(data):
            if not _is(node, "Product", "ProductGroup"):
                continue
            source = [node.get("offers"), node.get("hasVariant")]
            offers = []
            for o in _walk(source):
                if not _is(o, "Offer", "AggregateOffer") and "price" not in o:
                    continue
                spec = o.get("priceSpecification")
                spec = spec[0] if isinstance(spec, list) and spec else spec
                spec = spec if isinstance(spec, dict) else {}
                price = parse_price(o.get("price") or o.get("lowPrice") or spec.get("price"))
                offers.append((price, o.get("priceCurrency") or spec.get("priceCurrency"),
                               parse_stock(o.get("availability"))))
            if not offers:
                continue
            known = [s for _, _, s in offers if s is not None]
            stock = any(known) if known else None
            # Several variants: the cheapest one you can actually buy.
            pool = [o for o in offers if o[0] and o[2] is not False] or [o for o in offers if o[0]]
            best = min(pool, key=lambda o: o[0]) if pool else (None, None, None)
            return node.get("name"), best[0], best[1], stock
    return None, None, None, None


def parse_product(html, url=""):
    page = _Page()
    page.feed(html)
    m = page.meta
    name, price, cur, stock = _from_ld(page.ld)

    def first(*keys):
        return next((m[k] for k in keys if m.get(k)), None)

    if price is None:
        price = parse_price(first("product:sale_price:amount", "product:price:amount",
                                  "og:price:amount", "price"))
    if stock is None:
        stock = parse_stock(first("product:availability", "og:availability", "availability"))
    cur = cur or first("product:price:currency", "og:price:currency", "pricecurrency") or "USD"
    name = name or first("og:title") or page.title or urllib.parse.urlsplit(url).netloc
    if price is None and stock is None:
        raise WatchError("This page does not publish a price or stock status the watcher can read")
    return Quote(" ".join(str(name).split())[:140], price, str(cur).upper()[:3], stock)


def product_quote(url):
    return parse_product(fetch(url), url)
