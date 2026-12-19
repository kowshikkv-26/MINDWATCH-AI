#!/usr/bin/env python3
"""Static SPA HTTP server with History API fallback to index.html."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

FRONTEND_DIR = Path(__file__).resolve().parent


class SPAHandler(SimpleHTTPRequestHandler):
    """Serve static assets directly and fall back to index.html for SPA routes."""

    def do_GET(self):
        parsed = urlparse(self.path)
        rel = unquote(parsed.path).lstrip("/")
        candidate = (FRONTEND_DIR / rel).resolve()
        if rel and candidate.is_file() and FRONTEND_DIR in candidate.parents:
            return super().do_GET()
        if "." not in Path(rel).name:
            self.path = "/index.html"
        return super().do_GET()


def main():
    handler = partial(SPAHandler, directory=str(FRONTEND_DIR))
    server = ThreadingHTTPServer(("127.0.0.1", 8080), handler)
    print(f"Serving SPA on http://127.0.0.1:8080 from {FRONTEND_DIR}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
