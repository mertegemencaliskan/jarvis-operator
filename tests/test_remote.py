import unittest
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
