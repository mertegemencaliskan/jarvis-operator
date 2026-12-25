"""Fast, deterministic command grammar for the operator.

The grammar is deliberately tiny: a command is a verb plus a small set of
typed arguments. Anything outside the grammar is rejected before it can
reach a driver. Parsing is streaming-friendly (line-by-line) so a partial
transcript can be checked as it arrives.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Iterator, Optional

VERBS = ("open", "click", "type", "scroll", "press", "screenshot", "stop")
TARGETS = ("app", "window", "point", "text")
MODES = ("dry_run", "guide", "drive")
_VERBS = frozenset(VERBS)
_TARGETS = frozenset(TARGETS)
_MODES = frozenset(MODES)

@dataclass(frozen=True, slots=True)
class Command:
    verb: str
    target: Optional[str] = None
    value: Optional[str] = None
    mode: str = "dry_run"
    raw: str = ""
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"verb": self.verb, "target": self.target, "value": self.value,
                "mode": self.mode, "raw": self.raw, "extra": dict(self.extra)}


class GrammarError(ValueError):
    pass


def _split(line: str) -> list[str]:
    if '"' not in line and "'" not in line:
        return line.split()
    parts, buf, quote = [], "", None
    for ch in line:
        if quote:
            if ch == quote:
                quote = None
            else:
                buf += ch
        elif ch == '"' or (ch == "'" and not buf):
            quote = ch
        elif ch.isspace():
            if buf:
                parts.append(buf); buf = ""
        else:
            buf += ch
    if quote:
        raise GrammarError("unterminated quote")
    if buf:
        parts.append(buf)
    return parts


def parse(line: str) -> Command:
    """Parse one line. Raises GrammarError on anything off-grammar."""
    if not isinstance(line, str) or not line.strip():
        raise GrammarError("empty command")
    tokens = _split(line.strip())
    if not tokens:
        raise GrammarError("empty command")
    verb = tokens[0].lower()
    if verb not in _VERBS:
        raise GrammarError(f"unknown verb: {verb!r}")
    mode = "dry_run"
    args: list[str] = []
    for tok in tokens[1:]:
        if tok[:2] == "--" and tok[:7].lower() == "--mode=":
            mode = tok[7:].lower()
            if mode not in _MODES:
                raise GrammarError(f"unknown mode: {mode!r}")
        else:
            args.append(tok)
    if verb in ("stop", "screenshot"):
        if args:
            raise GrammarError(f"{verb} takes no arguments")
        return Command(verb=verb, mode=mode, raw=line)
    if verb == "press":
        if len(args) != 1:
            raise GrammarError("press requires exactly one key")
        return Command(verb=verb, value=args[0], mode=mode, raw=line)
    if not args:
        raise GrammarError(f"{verb} requires a target")
    target = args[0].lower()
    if target not in _TARGETS:
        raise GrammarError(f"unknown target: {target!r}")
    value = " ".join(args[1:]) if len(args) > 1 else None
    if verb in ("open", "click", "scroll") and not value:
        raise GrammarError(f"{verb} {target} requires a value")
    if verb == "open" and target != "app":
        raise GrammarError("open requires app")
    if verb == "type" and target != "text":
        raise GrammarError("type only targets text")
    if verb == "type" and not value:
        raise GrammarError("type requires text")
    return Command(verb=verb, target=target, value=value, mode=mode, raw=line)


def parse_stream(lines: Iterable[str]) -> Iterator[Command]:
    """Yield commands as complete lines arrive; skip blank lines."""
    for line in lines:
        if line.strip():
            yield parse(line)


def is_valid(line: str) -> bool:
    try:
        parse(line)
        return True
    except GrammarError:
        return False
