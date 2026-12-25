#!/usr/bin/env python3
"""CLI: parse, preview, and (when confirmed) drive grammar commands."""
from __future__ import annotations

import argparse, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from operator_core import api  # noqa: E402

def load_config(path: str | None) -> dict:
    if not path:
        return {}
    cfg = Path(path)
    if not cfg.is_file():
        raise FileNotFoundError(f"config file not found: {path}")
    return json.loads(cfg.read_text())

def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="jarvis-operator (reference)")
    p.add_argument("--config", help="JSON config (see config.example.json)")
    p.add_argument("--mode", help="command mode (dry_run|guide|drive)")
    p.add_argument("--confirm", action="store_true", help="confirm a Drive preview")
    p.add_argument("--reset", action="store_true", help="clear emergency-stop latch")
    p.add_argument("command", nargs="*", help='e.g. open app Safari --mode=guide')
    args = p.parse_args(argv)
    try:
        op = api.Operator(load_config(args.config))
    except (OSError, json.JSONDecodeError) as exc:
        p.error(str(exc))
    if args.reset:
        op.reset(); print(json.dumps({"status": "reset"})); return 0
    if not args.command:
        p.error("no command given")
    line = " ".join(args.command)
    if args.mode is not None:
        line = f"{line} --mode={args.mode}"
    result = op.handle(line, confirm=args.confirm)
    print(json.dumps(result, indent=2))
    return 0 if result.get("status") in ("preview", "ok", "stopped", "reset") else 2

if __name__ == "__main__":
    raise SystemExit(main())
