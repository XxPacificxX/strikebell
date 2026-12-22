"""Run with: python -m dipperwatch"""
import argparse
import sys
import threading
import webbrowser

from . import __version__, config, storage
from .server import Handler, Server
from .watcher import watch_forever


def main():
    parser = argparse.ArgumentParser(prog="dipperwatch", description="Watch stock, crypto and product prices.")
    parser.add_argument("--no-browser", action="store_true", help="do not open the dashboard on start")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args()

    url = f"http://localhost:{config.PORT}"
    try:
        server = Server(("127.0.0.1", config.PORT), Handler)
    except OSError:
        print(f"Port {config.PORT} is in use. Dipperwatch may already be running at {url}")
        return 1
    storage.init()
    threading.Thread(target=watch_forever, daemon=True).start()
    print(f"Dipperwatch is running at {url} (close this window to stop)", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
