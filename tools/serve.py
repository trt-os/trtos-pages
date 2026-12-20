#!/usr/bin/env python3
"""Serves boot/index.html on localhost with the cross-origin isolation headers, and the local package pool (built by mkpool.py) at /pool/. Usage: serve.py [port]"""
import functools, http.server, os, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        full = super().translate_path(path)  # below boot/, already sanitised
        rel = os.path.relpath(full, ROOT / "boot" / "pool")
        return str(ROOT / "pool" / rel) if path.startswith("/pool/") else full

    def end_headers(self):
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
boot = ROOT / "boot"
print(f"http://localhost:{port}/")
http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=str(boot))).serve_forever()
