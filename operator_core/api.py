"""Framework-free API surface: pure functions over parsed commands."""
from __future__ import annotations

import os
from .grammar import GrammarError, parse
from .mac_driver import MacDriver
from .planner import Planner
from .remote_pc import RemotePcDriver
from .safety import Policy, SafetyGate

class Operator:
    def __init__(self, config: dict | None = None):
        config = config or {}
        self.gate = SafetyGate(Policy.from_config(config))
        self.planner = Planner(self.gate, config.get("default_target", "auto"))
        self.mac = MacDriver(dry_run=config.get("dry_run") is not False)
        self.pc = RemotePcDriver(config.get("pc_url", ""), os.getenv("JARVIS_WINDOWS_NODE_TOKEN", ""))

    def handle(self, line: str, *, target="auto", confirm: bool = False) -> dict:
        try:
            cmd = parse(line)
        except GrammarError as exc:
            return {"status": "rejected", "error": str(exc)}
        if cmd.verb == "stop":
            return {"status": self.gate.emergency_stop()}
        if target not in ("auto", "mac", "pc"):
            return {"status": "rejected"}
        if target != "auto":
            cmd.extra["node"] = target
        ok, reason = self.gate.authorize(cmd, confirm=confirm)
        if not ok:
            return {"status": "blocked", "reason": reason, "command": cmd.to_dict()}
        driver = self.pc if self.planner.route(cmd) == "pc" else self.mac
        if self.mac.dry_run or cmd.mode != "drive":
            return {"status": "preview", "driver": self.planner.route(cmd), "command": cmd.to_dict()}
        return driver.execute(cmd)

    def reset(self) -> None:
        self.gate.reset()
