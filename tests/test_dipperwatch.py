import os
import tempfile
import unittest
from pathlib import Path

os.environ["DIPPERWATCH_NO_TOAST"] = "1"
_tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["DIPPERWATCH_DB"] = str(Path(_tmp.name) / "test.db")
from dipperwatch import actions, sources, storage, watcher
from dipperwatch.sources import Quote


class Parsing(unittest.TestCase):
    def test_prices(self):
        for raw, want in [("$1,299.00", 1299), ("1.299,00 €", 1299), ("1,299", 1299), ("19,99", 19.99),
                          (5, 5), ("£51.77", 51.77), ("1 299,50 kr", 1299.5), ("sold out", None), (None, None)]:
            self.assertEqual(sources.parse_price(raw), want, raw)

    def test_json_ld_picks_cheapest_available(self):
        q = sources.parse_product('''<script type="application/ld+json">{"@graph":[{"@type":"Product","name":"Mug",
          "offers":[{"@type":"Offer","price":"8","priceCurrency":"EUR","availability":"https://schema.org/OutOfStock"},
          {"@type":"Offer","price":"12.50","priceCurrency":"EUR","availability":"https://schema.org/InStock"}]}]}</script>''')
        self.assertEqual((q.name, q.price, q.currency, q.in_stock), ("Mug", 12.5, "EUR", True))

    def test_meta_and_microdata(self):
        q = sources.parse_product('<title>Lamp</title><meta property="product:price:amount" content="30.00">'
                                  '<meta property="product:availability" content="out of stock">')
        self.assertEqual((q.name, q.price, q.in_stock), ("Lamp", 30, False))
        q = sources.parse_product('<span itemprop="price">$7.25</span><link itemprop="availability" href="http://schema.org/InStock">')
        self.assertEqual((q.price, q.in_stock), (7.25, True))

    def test_unreadable_page(self):
        with self.assertRaises(sources.WatchError):
            sources.parse_product("<title>Hello</title>")

    def test_normalize(self):
        self.assertEqual(sources.normalize("crypto", "btc-usd"), "BTC")
        self.assertEqual(sources.normalize("stock", " $aapl"), "AAPL")
        for bad in ("file:///c:/x", "hello"):
            with self.assertRaises(sources.WatchError):
                sources.normalize("product", bad)


class Alerts(unittest.TestCase):
    def setUp(self):
        with storage.db() as con:
            con.executescript(storage.SCHEMA)
            con.execute("DELETE FROM items")
            self.id = con.execute("INSERT INTO items(kind,query,name,currency,price,in_stock,checked)"
                                  " VALUES('product','u','Mug','USD',20,0,0)").lastrowid

    def feed(self, price, stock):
        watcher.record(self.id, Quote("Mug", price, "USD", stock))
        return len(storage.state()["events"])

    def test_price_alert_fires_once_per_crossing(self):
        actions.api_alert({"id": self.id, "type": "below", "target": "15"})
        self.assertEqual([self.feed(p, False) for p in (18, 14, 13, 15.01, 14.9, 18, 14)], [0, 1, 1, 1, 1, 1, 2])

    def test_already_met_fires_immediately(self):
        self.assertTrue(actions.api_alert({"id": self.id, "type": "below", "target": "25"})["fired"])

    def test_restock(self):
        actions.api_alert({"id": self.id, "type": "restock"})
        self.assertEqual([self.feed(20, s) for s in (False, None, True, True, False, True)], [0, 0, 1, 1, 1, 2])

    def test_delete_cascades(self):
        actions.api_alert({"id": self.id, "type": "below", "target": "25"})
        actions.POSTS["/api/delete"]({"id": self.id})
        self.assertEqual(storage.state(), {"items": [], "events": []})
        watcher.record(self.id, Quote("Mug", 1, "USD"))  # late result for a removed item


if __name__ == "__main__":
    unittest.main()
