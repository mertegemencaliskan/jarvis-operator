import json
import re
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch
import remote_server as server


class TicketTests(unittest.TestCase):
    def setUp(self):
        server.pending = None
        server.OPERATOR = server.api.Operator({"safety": {"allowed_apps": ["Safari"]}})

    def preview(self):
        return server.dispatch({"command": "open app Safari --mode=drive", "target": "pc"})["ticket"]

    def test_confirm_requires_ticket(self):
        self.assertEqual(server.dispatch({"confirm": True})["status"], "rejected")

    def test_single_use_and_target(self):
        ticket = self.preview()
        result = server.dispatch({"confirm": ticket})
        self.assertEqual((result["driver"], result["status"]), ("pc", "preview"))
        self.assertEqual(server.dispatch({"confirm": ticket})["status"], "rejected")

    def test_deny(self):
        ticket = self.preview()
        server.dispatch({"deny": ticket})
        self.assertEqual(server.dispatch({"confirm": ticket})["status"], "rejected")

    def test_expiry(self):
        ticket = self.preview()
        with patch("time.monotonic", return_value=float("inf")):
            self.assertEqual(server.dispatch({"confirm": ticket})["status"], "cancelled")

    def test_stop_invalidates_preview(self):
        ticket = self.preview()
        server.dispatch({"command": "stop"})
        self.assertEqual(server.dispatch({"confirm": ticket})["status"], "rejected")
        self.assertEqual(server.dispatch({"command":"screenshot"})["status"], "blocked")

    def test_invalid_open(self):
        self.assertEqual(server.dispatch({"command":"open text Safari"})["status"], "rejected")


class WebUiTests(unittest.TestCase):
    def test_http_error_does_not_report_success(self):
        html = (Path(__file__).resolve().parents[1] / "web/index.html").read_text()
        script = re.search(r"<script>(.*)</script>", html, re.S).group(1)
        harness = f"""
const els = {{}};
const makeEl = (id) => ({{
  id, value: "", textContent: "", innerHTML: "", disabled: false,
  classList: {{ _s: new Set(), add(c){{this._s.add(c)}}, remove(c){{this._s.delete(c)}}, toggle(c, v){{v ? this._s.add(c) : this._s.delete(c)}}, contains(c){{return this._s.has(c)}} }},
  setAttribute(){{}}, addEventListener(){{}}, querySelectorAll(){{return [{{}},{{}},{{}}]}}
}});
for (const id of ["token","target","mode","cmd","ptt","ptt-hint","preview","status","out","btn-preview","btn-confirm","btn-deny","btn-stop"]) els[id] = makeEl(id);
els.token.value = "wrong-token"; els.target.value = "auto"; els.mode.value = "dry_run"; els.cmd.value = "open app Safari";
globalThis.document = {{ getElementById: (id) => els[id] }};
globalThis.window = {{}};
globalThis.navigator = {{ language: "en-US" }};
globalThis.fetch = async () => ({{ ok: false, status: 401, json: async () => ({{ error: "unauthorized" }}) }});
{script}
(async () => {{
  await preview();
  const prev = {{ status: els.status.textContent, err: els.status.classList.contains("err") }};
  await emergencyStop();
  const stop = {{ status: els.status.textContent, err: els.status.classList.contains("err") }};
  console.log(JSON.stringify({{ prev, stop }}));
}})();
"""
        out = subprocess.check_output(["node", "-e", harness], text=True)
        res = json.loads(out)
        self.assertTrue(res["prev"]["err"], res)
        self.assertIn("unauthorized", res["prev"]["status"])
        self.assertTrue(res["stop"]["err"], res)
        self.assertIn("unauthorized", res["stop"]["status"])
