# Jarvis Operator for agents

Start with the [README](README.md) and [details](docs/DETAILS.md). Work in a fresh checkout or inspect existing changes first.

## Local verification

Use Python 3.10+ on the Mac. Expect a JSON preview with no app launch.

```bash
python3 -m unittest discover -s tests -v
python3 jarvis_operator.py --config config.example.json "open app Safari --mode=guide"
```

Expect 12 tests. Report failures and skips separately. Stop before live integration if a check fails.

## Operating boundaries

- Keep `dry_run` true. Use the example directly or make a new ignored config.json without overwriting an existing one.
- Keep remote_server.py on loopback. Supply JARVIS_OPERATOR_TOKEN through the environment only, with at least 32 random characters. Never log it. Let the owner paste it.
- Use the manual field when on-device voice is unavailable. Never substitute a cloud recognizer.
- Every remote Drive action needs a fresh human decision. Do not send confirm, use CLI --confirm or enable a PC tunnel during setup.
- Stop latches in the server process. A new CLI process cannot reset it. Restart the server only with owner approval.
- Review windows_node/README_WINDOWS.md before pairing. Use an independent node secret.

## Handoff

Report the checkout, prerequisites, test totals and any changes made. Identify untested hardware.
Keep screenshots synthetic and inspect both themes. Update the static tests badge if the suite changes.
