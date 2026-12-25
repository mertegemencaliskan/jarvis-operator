"""Windows-node client: forwards validated commands over a token-guarded
local HTTP call. No network access happens unless a URL + token are set."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from .grammar import Command


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class RemotePcDriver:
    def __init__(self, url: str = "", token: str = ""):
        self.url = url.rstrip("/")
        self.token = token
        self._client = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)

    @property
    def configured(self) -> bool:
        return self.url == "http://127.0.0.1:18781" and len(self.token) >= 32

    def execute(self, cmd: Command) -> dict:
        if not self.configured:
            return {"status": "unconfigured", "driver": "pc", "command": cmd.to_dict()}
        if cmd.mode != "drive":
            return {"status": "preview", "driver": "pc", "command": cmd.to_dict()}
        req = urllib.request.Request(
            f"{self.url}/execute",
            data=json.dumps(cmd.to_dict()).encode(),
            headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"},
            method="POST")
        try:
            with self._client.open(req, timeout=4) as resp:  # noqa: S310 - operator-configured URL
                return json.loads(resp.read().decode() or "{}")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            return {"status": "error", "driver": "pc", "reason": str(exc), "command": cmd.to_dict()}
