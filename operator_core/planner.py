"""Tiny planner: split a request into grammar lines, resolve Auto target,
and never emit a Drive command without an explicit mode flag."""
from __future__ import annotations

from .grammar import Command, parse
from .safety import SafetyGate

class Planner:
    def __init__(self, gate: SafetyGate, default_target: str = "auto"):
        self.gate = gate
        self.default_target = default_target

    def plan(self, text: str) -> list[Command]:
        out = []
        for line in text.replace(";", "\n").splitlines():
            if line.strip():
                out.append(parse(line))
        return out

    def route(self, cmd: Command) -> str:
        # Auto: prefer local Mac unless the command is PC-tagged via extra.
        return cmd.extra.get("node", "pc" if self.default_target == "pc" else "mac")

    def authorize_all(self, commands: list[Command], *, confirm: bool = False) -> list[tuple[bool, str]]:
        return [self.gate.authorize(c, confirm=confirm) for c in commands]
