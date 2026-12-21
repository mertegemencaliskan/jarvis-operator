import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from operator_core import api, grammar, safety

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

if __name__ == "__main__":
    unittest.main()
