<p align="center">
  <img src="docs/hero.png" width="100%" alt="Jarvis Operator · Browser remote for Mac and Windows">
</p>

<p align="center">
  <a href="https://github.com/mertegemencaliskan/jarvis-operator/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/mertegemencaliskan/jarvis-operator?color=4c8dff"></a>
  <img alt="Platform" src="https://img.shields.io/badge/platform-macOS%20%2B%20Windows-black">
  <a href="tests/"><img alt="Tests" src="https://img.shields.io/badge/tests-12%20passing-238636"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-blue"></a>
</p>

**Jarvis Operator** lets you speak or type a command in a browser, see which computer will handle it, and decide whether to proceed. Try a preview on your Mac with Python alone.

- **Choose a target.** Auto defaults to Mac. Add a Windows 10/11 receiver over a private tunnel for PC commands.
- **See each step.** The parser yields one command per complete line. A direct command needs no language model.
- **Keep the last word.** Confirm or deny a remote Drive ticket within 30 seconds. Emergency stop blocks further actions until restart.
- **Know the limits.** This reference edition can launch Safari or Notes on Mac and Calculator on Windows. Dry-Run is on by default.

## Install

### Ask your AI agent

```text
Set up a local checkout of https://github.com/mertegemencaliskan/jarvis-operator on this Mac.
Follow AGENTS.md and run python3 -m unittest discover -s tests -v after checking prerequisites.
Keep dry_run enabled and use config.example.json for a Guide preview of open app Safari.
Show me the parsed command, target and test results. Leave Drive, networking and
voice permissions unchanged. Never print a token.
```

### Manual quickstart

Use Python 3.10+ on the Mac. Expect a JSON preview with no app launch.

```bash
git clone https://github.com/mertegemencaliskan/jarvis-operator.git
cd jarvis-operator
python3 -m unittest discover -s tests -v
python3 jarvis_operator.py --config config.example.json "open app Safari --mode=guide"
```

To try the remote, run these commands in the same directory. Open
[the local page](http://127.0.0.1:18780), paste the token, then clear the clipboard.
Stop the server with Control-C and unset the token when finished.

```bash
export JARVIS_OPERATOR_TOKEN="$(openssl rand -hex 32)"
printf %s "$JARVIS_OPERATOR_TOKEN" | pbcopy
python3 remote_server.py
```

## A closer look

### From the phone to the desktop

Choose Mac or PC, select a mode and hold to talk or type. This Playwright capture of
[the web remote](web/index.html) uses a simulated Safari ticket and screenshot-specific
colors. The shipped page uses a dark theme.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/remote-ui-dark.png">
    <img src="docs/remote-ui-light.png" width="360" alt="Mobile remote with a pending Safari launch, Confirm, Deny and Emergency stop">
  </picture>
</p>

### Preview or execute

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/modes-dark.png">
    <img src="docs/modes-light.png" width="100%" alt="Dry-Run and Guide preview only. Remote Drive requires a confirmed ticket.">
  </picture>
</p>

Guide shows a text preview. A future overlay could highlight the target while leaving the click to you.
Even in Drive, the default configuration keeps confirmed actions in preview.

### From grammar to action

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/pipeline-dark.png">
    <img src="docs/pipeline-light.png" width="100%" alt="Direct commands and streamed lines pass through a safety gate before dispatch.">
  </picture>
</p>

The diagram includes **design extensions**. The public parser accepts streamed lines, and
the server checks one request at a time. Overlapping a planner with those checks, AX/UIA
drivers and double-Esc or mouse interrupts are integration ideas. Use **Emergency stop** in the remote.

The fast path measured **0.143 ms median** over 1,000 authenticated loopback HTTP previews
of `open app Safari` using a fresh Python HTTP connection per request on one Mac.
Phone networking, speech and app launch time are excluded.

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
`System.Speech` recognizer (pythonnet). It prints the transcript and
keeps it in the console. It never executes anything itself.

## Opt-in Drive scope

Copy `config.example.json` to `config.json`. Set `dry_run` to false in config.json and restart to allow execution.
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

## Parser benchmark

Measured on one Apple Silicon laptop, Python 3.13, v0.1.0.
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

## For agents

Read [AGENTS.md](AGENTS.md) for setup and verification or [llms.txt](llms.txt) for a short overview.

[MIT license](LICENSE)
