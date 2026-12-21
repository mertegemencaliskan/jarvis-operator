"""Windows node agent: token-guarded localhost receiver (dry-run default)."""
from __future__ import annotations
import json, os
from http.server import BaseHTTPRequestHandler, HTTPServer

TOKEN = os.environ.get("JARVIS_WINDOWS_NODE_TOKEN", "")

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if not TOKEN or self.headers.get("Authorization") != f"Bearer {TOKEN}":
            self.send_response(401); self.end_headers(); return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if self.path != "/execute" or not 0 < length <= 16384: raise ValueError()
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict): raise ValueError()
        except ValueError:
            self.send_error(400)
            return
        status = "refused"
        if (os.getenv("ALLOW_CALCULATOR") == "1" and payload.get("mode") == "drive"
                and payload.get("verb") == "open" and payload.get("target") == "app"
                and str(payload.get("value")).lower() == "calculator"):
            import subprocess
            subprocess.Popen([os.path.join(os.environ["SystemRoot"], "System32", "calc.exe")])
            status = "ok"
        body = json.dumps({"status": status, "driver": "pc", "command": payload}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *args): pass

if __name__ == "__main__":
    if len(TOKEN) < 32 or TOKEN.startswith("REPLACE"): raise SystemExit("set JARVIS_WINDOWS_NODE_TOKEN")
    HTTPServer(("127.0.0.1", 18781), Handler).serve_forever()
