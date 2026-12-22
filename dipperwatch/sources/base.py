"""What every price source shares: the Quote it returns and the HTTP client."""
import gzip
import json
import urllib.error
import urllib.request
from dataclasses import dataclass

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/140.0 Safari/537.36")
MAX_BYTES = 8_000_000


class WatchError(Exception):
    """A problem worth showing to the user as is."""


@dataclass
class Quote:
    name: str
    price: float | None
    currency: str
    in_stock: bool | None = None
    previous: float | None = None  # yesterday's close, or the price 24h ago


def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/json;q=0.9,*/*;q=0.8"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read(MAX_BYTES)
            if r.headers.get("Content-Encoding") == "gzip" or body[:2] == b"\x1f\x8b":
                body = gzip.decompress(body)
            return body.decode(r.headers.get_content_charset() or "utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 429, 503):
            raise WatchError(f"The site refused an automated check (HTTP {e.code})") from e
        if e.code == 404:
            raise WatchError("Not found (HTTP 404)") from e
        raise WatchError(f"The site returned HTTP {e.code}") from e
    except (OSError, ValueError, EOFError, LookupError) as e:
        raise WatchError(f"Could not reach the site: {e}") from e


def fetch_json(url):
    try:
        return json.loads(fetch(url))
    except json.JSONDecodeError as e:
        raise WatchError("The price source sent an unreadable reply") from e
