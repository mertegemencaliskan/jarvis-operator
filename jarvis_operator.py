#!/usr/bin/env python3
"""CLI: parse, preview, and (when confirmed) drive grammar commands."""
from __future__ import annotations

import argparse, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from operator_core import api  # noqa: E402

def load_config(path: str | None) -> dict:
    if path and Path(path).is_file():
        return json.loads(Path(path).read_text())
    return {}

def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="jarvis-operator (reference)")
    p.add_argument("--config", help="JSON config (see config.example.json)")
    p.add_argument("--confirm", action="store_true", help="confirm a Drive preview")
    p.add_argument("--reset", action="store_true", help="clear emergency-stop latch")
    p.add_argument("command", nargs="*", help='e.g. open app Safari --mode=guide')
    args = p.parse_args(argv)
    op = api.Operator(load_config(args.config))
    if args.reset:
        op.reset(); print(json.dumps({"status": "reset"})); return 0
    if not args.command:
        p.error("no command given")
    result = op.handle(" ".join(args.command), confirm=args.confirm)
    print(json.dumps(result, indent=2))
    return 0 if result.get("status") in ("preview", "ok", "stopped", "reset") else 2

if __name__ == "__main__":
    raise SystemExit(main())
