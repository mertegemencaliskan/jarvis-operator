#!/usr/bin/env python3
"""Localhost-only, token-authenticated control server. Binds 127.0.0.1."""
from __future__ import annotations

import argparse, json, os, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from operator_core import api  # noqa: E402

TOKEN = os.environ.get("JARVIS_OPERATOR_TOKEN", "")
import secrets, time
ROOT = Path(__file__).resolve().parent
config = ROOT / "config.json"
OPERATOR = api.Operator(json.loads((config if config.exists() else ROOT / "config.example.json").read_text()))
pending = None

def dispatch(payload):
    # Single-thread server serializes ticket consumption and dispatch.
    global pending
    if "deny" in payload or "confirm" in payload:
        ticket = payload.get("deny", payload.get("confirm"))
        if not pending or not isinstance(ticket, str) or not secrets.compare_digest(ticket, pending[0]):
            return {"status": "rejected"}
        _, deadline, line, target = pending
        pending = None
        if "deny" in payload or time.monotonic() >= deadline:
            return {"status": "cancelled"}
        return OPERATOR.handle(line, target=target, confirm=True)
    pending = None
    line, target = payload.get("command"), payload.get("target", "auto")
    result = OPERATOR.handle(line, target=target)
    if result.get("reason", "").startswith("preview required"):
        ticket = secrets.token_urlsafe(24)
        pending = (ticket, time.monotonic() + 30, line, target)
        result.update(status="pending", ticket=ticket, target=target, reason="Confirm or deny within 30 seconds")
    return result

class Handler(BaseHTTPRequestHandler):
    timeout = 5
    def _json(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def _authed(self):
        return TOKEN and secrets.compare_digest(self.headers.get("Authorization", "").encode(), f"Bearer {TOKEN}".encode())
    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write((ROOT / "web/index.html").read_bytes())
            return
        if self.path == "/health": return self._json(200, {"status": "ok"})
        return self._json(404, {"error": "not found"})
    def do_POST(self):
        if not self._authed(): return self._json(401, {"error": "unauthorized"})
        if self.path != "/execute": return self._json(404, {})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 4096: return self._json(413, {})
            payload = json.loads(self.rfile.read(length) or b"{}")
            result = dispatch(payload)
            return self._json(200, result)
        except Exception as exc:  # noqa: BLE001 - surface to local caller only
            return self._json(400, {"error": str(exc)})
    def log_message(self, *args):  # keep stdout clean
        pass

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=18780)
    args = p.parse_args()
    if args.host not in ("127.0.0.1", "localhost"):
        raise SystemExit("remote_server binds localhost only")
    if len(TOKEN) < 32 or TOKEN.startswith("REPLACE"):
        raise SystemExit("set JARVIS_OPERATOR_TOKEN before starting")
    HTTPServer((args.host, args.port), Handler).serve_forever()

if __name__ == "__main__":
    main()
