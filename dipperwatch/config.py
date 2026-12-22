"""Settings. Each one can be changed with an environment variable."""
import os
from pathlib import Path

DB = Path(os.environ.get("DIPPERWATCH_DB") or Path.home() / ".dipperwatch" / "dipperwatch.db")
PORT = int(os.environ.get("DIPPERWATCH_PORT") or 8765)
TOASTS = not os.environ.get("DIPPERWATCH_NO_TOAST")

INTERVAL = {"stock": 300, "crypto": 300, "product": 1800}  # seconds between checks
KINDS = tuple(INTERVAL)
