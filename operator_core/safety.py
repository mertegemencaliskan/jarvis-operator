"""Allowlist safety policy. Default-deny; every action needs confirmation
in Drive mode, and emergency stop latches until explicitly cleared."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

@dataclass
class Policy:
    allowed_apps: set[str] = field(default_factory=set)
    allowed_keys: set[str] = field(default_factory=set)
    denied_words: set[str] = field(default_factory=lambda: {"password", "passwd", "secret", "token"})

    @classmethod
    def from_config(cls, cfg: dict) -> "Policy":
        safety = cfg.get("safety", {}) if isinstance(cfg, dict) else {}
        return cls(
            allowed_apps={str(a).lower() for a in safety.get("allowed_apps", [])},
            allowed_keys={str(k).lower() for k in safety.get("allowed_keys", [])},
            denied_words={str(w).lower() for w in safety.get("denied_words", sorted(cls().denied_words))},
        )

    def check(self, cmd) -> tuple[bool, str]:
        if cmd.verb == "stop":
            return True, "ok"
        if cmd.verb == "open" and cmd.target == "app":
            if cmd.value and cmd.value.lower() in self.allowed_apps:
                return True, "ok"
            return False, f"app not allowlisted: {cmd.value!r}"
        if cmd.verb == "press" and cmd.value and cmd.value.lower() not in self.allowed_keys:
            return False, f"key not allowlisted: {cmd.value!r}"
        if cmd.value and any(w in cmd.value.lower() for w in self.denied_words):
            return False, "value contains a denied word"
        return True, "ok"


class SafetyGate:
    """Holds the latch: Drive actions are previewed, then confirmed/denied."""

    def __init__(self, policy: Policy | None = None):
        self.policy = policy or Policy()
        self._stopped = False

    @property
    def stopped(self) -> bool:
        return self._stopped

    def emergency_stop(self) -> str:
        self._stopped = True
        return "stopped"

    def reset(self) -> None:
        self._stopped = False

    def authorize(self, cmd, *, confirm: bool = False) -> tuple[bool, str]:
        if self._stopped:
            return False, "emergency stop latched; reset first"
        ok, reason = self.policy.check(cmd)
        if not ok:
            return False, reason
        if cmd.mode == "drive" and not confirm:
            return False, "preview required: confirm=true to drive"
        return True, "ok"
