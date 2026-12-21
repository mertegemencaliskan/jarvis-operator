# Windows 10/11 receiver

From this directory run `./install.ps1` in PowerShell. Set
`JARVIS_WINDOWS_NODE_TOKEN` to a separate random secret (32+ characters)
on both machines. Start `python win_operator_agent.py`. The node refuses
all actions unless you set `ALLOW_CALCULATOR=1` before startup. The only
enabled action then launches Calculator. Anyone with the node secret and
loopback access can request that action directly.

Keep the receiver on loopback. With OpenSSH configured over Tailscale,
run `ssh -N -L 127.0.0.1:18781:127.0.0.1:18781 YOUR_PC_HOST` on the Mac.
Choose PC, preview `open app Calculator` in Drive mode and confirm within
30 seconds. Stop the receiver and close the tunnel to disconnect.
