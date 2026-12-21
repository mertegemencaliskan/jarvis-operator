"""macOS driver. Every method is a dry-run no-op by default; real input
injection is intentionally left to the operator who enables it locally."""
from __future__ import annotations

from .grammar import Command

class MacDriver:
    def __init__(self, dry_run: bool = True):
        self.dry_run = dry_run

    def execute(self, cmd: Command) -> dict:
        if self.dry_run or cmd.mode in ("dry_run", "guide"):
            return {"status": "preview", "driver": "mac", "command": cmd.to_dict()}
        apps = {"safari": "com.apple.Safari", "notes": "com.apple.Notes"}
        if cmd.verb == "open" and cmd.target == "app" and cmd.value.lower() in apps:
            import subprocess
            subprocess.run(["/usr/bin/open", "-b", apps[cmd.value.lower()]], check=True, timeout=4)
            return {"status": "ok", "driver": "mac"}
        return {"status": "refused", "driver": "mac",
                "reason": "only Safari and Notes can be launched",
                "command": cmd.to_dict()}
