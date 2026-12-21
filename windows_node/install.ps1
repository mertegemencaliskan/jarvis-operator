# Reference installer: creates a venv and installs requirements. Run as your own user.
$ErrorActionPreference = "Stop"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Write-Host "Done. Set JARVIS_WINDOWS_NODE_TOKEN, then run .\.venv\Scripts\python.exe win_operator_agent.py"
