# jarvis-operator

A safe, grammar-bounded computer-use operator — a public reference
edition. Commands are parsed against a tiny verb/target grammar,
checked against an allowlist, and previewed first. Drive mode never
executes on the first request: the server returns a `pending` ticket,
and a human confirms or denies it. Dry-Run is the default, and an
emergency stop latches until reset.

> Reference blueprint, not a turnkey desktop agent. The server is
> loopback-only and token-guarded; you own the allowlist and the
> confirmation decision. The browser stores the token only in the current page.

## Quickstart

```bash
cp config.example.json config.json
# edit config.json: keep "dry_run": true, keep secrets in environment variables

python3 -m unittest discover -s tests -v

# Server: serves the web UI on http://127.0.0.1:18780 (GET /) and the API.
# The token must be at least 32 characters.
export JARVIS_OPERATOR_TOKEN="$(openssl rand -hex 32)"
printf %s "$JARVIS_OPERATOR_TOKEN" | pbcopy
python3 remote_server.py
# then open http://127.0.0.1:18780 in a browser

# CLI: quote the entire command as one argument.
python3 jarvis_operator.py --config config.json "open app Safari --mode=guide"
python3 jarvis_operator.py --config config.json "screenshot --mode=dry_run"
```

## Stream commands

The grammar yields one command per completed line, so a client can
render a plan while the next line arrives. This example only parses.

```python
from operator_core.grammar import parse_stream
for command in parse_stream(["open app Notes", "press enter"]):
    print(command.to_dict())
```

The CLI runs one isolated command. Its explicit `--confirm` flag applies
only to that invocation. The remote uses the ticket flow below.

## Server contract

`POST /execute` (bearer token required), JSON in, JSON out:

```json
{ "command": "open app Safari --mode=drive", "target": "auto" }
```

- `command` — one grammar line, including `--mode=dry_run|guide|drive`.
- `target` — `"auto"` | `"mac"` | `"pc"` (`auto` resolves to Mac).
- Dry-Run / Guide → a preview result, nothing executed.
- Drive → `{ "status": "pending", "ticket": "…", "command": {} }`.
  Tickets expire after 30 seconds. A new preview replaces the previous one.
- `POST { "confirm": "<ticket>" }` → executes the pending command.
- `POST { "deny": "<ticket>" }` → discards it.
- `POST { "command": "stop" }` → emergency stop (latched).

The server binds `127.0.0.1:18780` only. `JARVIS_OPERATOR_TOKEN` must
be ≥ 32 characters; shorter or missing tokens refuse startup. The web
UI sends `Authorization: Bearer <token>`.

## Voice (on-device only)

The web UI uses `SpeechRecognition` with `processLocally = true`. If the
browser cannot guarantee on-device processing — or has no recognition
at all — voice input fails closed and only the manual command box
works. Hold the button to talk; release to preview. Final transcripts
are previewed, never auto-driven.

On Windows, `windows_node/win_ptt.py` uses the built-in offline
`System.Speech` recognizer (pythonnet). It prints the transcript and,
keeps it in the console. It never executes anything itself.

## Opt-in Drive scope

Set `dry_run` to false in config.json and restart to allow execution.
For PC setup see [Windows receiver](windows_node/README_WINDOWS.md).
For mobile access, serve port 18780 through Tailscale Serve with HTTPS
and restrict access to your own devices. Paste the generated token into
the UI and clear the clipboard. Only these launches are implemented:

- **Mac:** `Safari` and `Notes` (the `allowed_apps` in
  `config.example.json`).
- **PC:** `Calculator`, via a loopback tunnel to the Windows node
  (`pc_url` + `JARVIS_WINDOWS_NODE_TOKEN` in the node environment).

Anything else is blocked by the allowlist. Changing the list cannot enable arbitrary commands.

## Safety model

- Default-deny allowlist for apps and keys; denied words block typed text.
- `dry_run` / `guide` never inject input; `drive` requires a confirmed
  ticket (preview → confirm → execute).
- `stop` latches; restart the server to clear it. It cannot undo an action already dispatched.
- Server binds `127.0.0.1` only, bearer-token auth, token ≥ 32 chars.
- Voice is on-device only, fail-closed. No external realtime provider.
- Use a separate random secret for the PC tunnel. Never dictate credentials.

## Architecture

```mermaid
flowchart LR
  PTT[Hold-to-talk<br/>on-device SpeechRecognition] --> UI[Web UI<br/>127.0.0.1:18780]
  UI -->|POST /execute| RS[remote_server.py<br/>bearer token ≥ 32 chars]
  RS --> G[Grammar]
  G --> S[SafetyGate: allowlist + pending ticket]
  S -->|preview| M[Mac driver<br/>Safari / Notes]
  S -->|confirm| PC[Windows node<br/>Calculator via loopback tunnel]
  UI -->|deny / stop| RS
  classDef safe fill:#1f6feb,stroke:#0d1117,color:#fff
  class S safe
```

## Benchmarks (measured, reproducible)

Measured on one Apple Silicon laptop, Python 3.13, this commit.
Reproduce with:

```bash
python3 -c "
import time
from operator_core.grammar import parse
cmds = ['open app Safari', 'screenshot', 'press enter',
        'type text hello world', 'open app Notes --mode=guide']
N = 20000
t0 = time.perf_counter()
for _ in range(N):
    for c in cmds: parse(c)
dt = time.perf_counter() - t0
print(f'parses={N*len(cmds)} wall={dt:.3f}s per_parse_us={dt/(N*len(cmds))*1e6:.1f}')
"
/usr/bin/time -p python3 -m unittest discover -s tests
```

| Metric | Measured | How |
|---|---|---|
| Grammar parse throughput | 100,000 parses in 0.127 s (1.3 µs/parse) | script above |
| Unit test suite | 12 tests, 0.07 s wall | `python3 -m unittest discover -s tests` |

These are local smoke measurements of the reference code only — not a
claim of production readiness, and not a benchmark of any other system.

## License

MIT — see `LICENSE`.
