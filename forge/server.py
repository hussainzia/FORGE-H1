"""Local-only, read-only demo. No network route to equipment."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from . import ROOT
from .export import scene


class Lab(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        try:
            if url.path in ("/", "/index.html"):
                result = (ROOT / "index.html").read_bytes()
                kind = "text/html"
            elif url.path == "/api/run":
                q = parse_qs(url.query)
                seed = int(q["seed"][0])
                v = float(q["load"][0])
                if not (0 <= seed <= 999999 and 0.8 <= v <= 1.25):
                    raise ValueError()
                result = json.dumps(
                    scene(q["case"][0], seed, v), allow_nan=False
                ).encode()
                kind = "application/json"
            else:
                return self.send_error(404)
        except (KeyError, ValueError, RuntimeError):
            return self.send_error(422, "Outside model envelope")
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(result)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(result)


if __name__ == "__main__":
    print("FORGE-H1 at http://127.0.0.1:8787", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8787), Lab).serve_forever()
