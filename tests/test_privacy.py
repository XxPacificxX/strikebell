"""Guards the promise in PRIVACY.md. If a test here fails, the promise changed too."""
import io
import re
import unittest
from email.message import Message
from pathlib import Path
from unittest import mock
from urllib.parse import urlsplit

from strikebell import sources

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "strikebell"
ALLOWED_HOSTS = {"query1.finance.yahoo.com", "api.exchange.coinbase.com",
                 "localhost", "www.w3.org"}  # the last one names the SVG format and is never contacted
NETWORK = re.compile(r"urlopen|http\.client|\bsocket\b|\brequests\b|httpx|aiohttp|smtplib|ftplib|urlretrieve"
                     r"|sendBeacon|XMLHttpRequest|WebSocket|EventSource|curl|Invoke-WebRequest|Net\.WebClient")


def app_files():
    return [p for p in APP.rglob("*") if p.suffix in (".py", ".js", ".html", ".css")]


class Reply(io.BytesIO):
    headers = Message()


class Privacy(unittest.TestCase):
    def test_no_unknown_addresses(self):
        for path in app_files():
            for host in re.findall(r"(?:https?|wss?)://([\w.-]+)", path.read_text(encoding="utf-8")):
                self.assertIn(host, ALLOWED_HOSTS, f"{path.name} mentions a new address")

    def test_one_way_out(self):
        users = {p.relative_to(APP).as_posix() for p in app_files() if NETWORK.search(p.read_text(encoding="utf-8"))}
        self.assertEqual(users, {"sources/base.py"})

    def test_dashboard_only_talks_to_the_app(self):
        script = (APP / "web" / "app.js").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"fetch\(([^,]+),", script), ['"/api/" + path'])
        self.assertIn("default-src 'self'", (APP / "server.py").read_text(encoding="utf-8"))

    def test_requests_carry_only_what_is_needed(self):
        sent = []

        def fake(request, timeout):
            sent.append(request)
            return Reply(b"{}")

        with mock.patch("urllib.request.urlopen", fake):
            for kind, query in (("stock", "AAPL"), ("crypto", "BTC"), ("product", "https://shop.example.com/mug")):
                for lookup in (sources.get_quote, sources.get_history):
                    try:
                        lookup(kind, query)
                    except sources.WatchError:
                        pass  # the fake reply is empty
        hosts = {urlsplit(r.full_url).hostname for r in sent}
        self.assertEqual(hosts, {"query1.finance.yahoo.com", "api.exchange.coinbase.com", "shop.example.com"})
        for r in sent:
            self.assertEqual(set(r.headers), {"User-agent", "Accept-language", "Accept"})
            self.assertIsNone(r.data)

    def test_website_loads_nothing_from_elsewhere(self):
        page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        style = (ROOT / "docs" / "style.css").read_text(encoding="utf-8")
        self.assertNotRegex(page, r"<script|<iframe")
        self.assertNotRegex(page, r'(?:src|srcset)="(?:https?:)?//')
        self.assertNotRegex(page, r'<link[^>]+href="(?:https?:)?//')
        self.assertNotRegex(style, r"@import|url\(")


if __name__ == "__main__":
    unittest.main()
