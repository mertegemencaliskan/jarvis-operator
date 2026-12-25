import io, json, sys, unittest, urllib.error
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import jarvis_operator
from operator_core import api, grammar, remote_pc, safety

class GrammarTests(unittest.TestCase):
    def test_parse_open(self):
        c = grammar.parse("open app Safari")
        self.assertEqual((c.verb, c.target, c.value), ("open", "app", "Safari"))
    def test_rejects_unknown_verb(self):
        with self.assertRaises(grammar.GrammarError):
            grammar.parse("delete everything")
    def test_stream_skips_blank(self):
        cmds = list(grammar.parse_stream(["", "stop", "screenshot"]))
        self.assertEqual([c.verb for c in cmds], ["stop", "screenshot"])
    def test_apostrophe_in_words(self):
        self.assertEqual(grammar.parse("type text don't stop").value, "don't stop")
        self.assertEqual(grammar.parse("type text it's Mert's Mac").value, "it's Mert's Mac")
        with self.assertRaises(grammar.GrammarError):
            grammar.parse("type text 'unterminated")
    def test_command_uses_slots_for_low_memory(self):
        c = grammar.parse("open app Safari --mode=guide")
        self.assertFalse(hasattr(c, "__dict__"))
        self.assertEqual((c.verb, c.target, c.value, c.mode), ("open", "app", "Safari", "guide"))

class SafetyTests(unittest.TestCase):
    def test_allowlist_blocks_unknown_app(self):
        op = api.Operator({"safety": {"allowed_apps": ["Safari"]}})
        self.assertEqual(op.handle("open app Terminal")["status"], "blocked")
    def test_drive_requires_confirm(self):
        op = api.Operator({"safety": {"allowed_apps": ["Safari"]}})
        self.assertEqual(op.handle("open app Safari --mode=drive")["status"], "blocked")
    def test_emergency_stop_latches(self):
        op = api.Operator()
        self.assertEqual(op.handle("stop")["status"], "stopped")
        self.assertEqual(op.handle("screenshot")["status"], "blocked")

class CliTests(unittest.TestCase):
    def test_missing_config_raises(self):
        with self.assertRaises(FileNotFoundError):
            jarvis_operator.load_config("nonexistent_config_file.json")
    def test_unquoted_mode_flag(self):
        cfg = str(Path(__file__).resolve().parents[1] / "config.example.json")
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = jarvis_operator.main(["--config", cfg, "open", "app", "Safari", "--mode=guide"])
        self.assertEqual(rc, 0)
        res = json.loads(buf.getvalue())
        self.assertEqual((res["status"], res["command"]["mode"]), ("preview", "guide"))

class RemotePcTests(unittest.TestCase):
    def test_unreachable_pc_returns_error_dict(self):
        drv = remote_pc.RemotePcDriver("http://127.0.0.1:18781", "a" * 32)
        cmd = grammar.parse("open app Calculator --mode=drive")
        with patch("urllib.request.OpenerDirector.open", side_effect=urllib.error.URLError("connection refused")):
            res = drv.execute(cmd)
        self.assertEqual((res["status"], res["driver"]), ("error", "pc"))
        self.assertIn("connection refused", res["reason"])

if __name__ == "__main__":
    unittest.main()
