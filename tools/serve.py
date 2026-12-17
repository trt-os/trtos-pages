#!/usr/bin/env python3
"""Serves boot/index.html on localhost with the cross-origin isolation headers. Usage: serve.py [port]"""
import functools, http.server, pathlib, sys

class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
boot = pathlib.Path(__file__).resolve().parent.parent / "boot"
print(f"http://localhost:{port}/")
http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=str(boot))).serve_forever()
