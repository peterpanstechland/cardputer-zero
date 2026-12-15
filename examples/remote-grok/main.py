"""SSH client only. The remote host owns the Grok credentials and tmux session."""
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

quick = sys.argv[1:] == ["--home"]
config = Path.home() / ".config" / "cz-remote-grok" / "host"
default = config.read_text().strip() if config.is_file() else ""
print("\033[1;34mREMOTE GROK\033[0m   SSH to Linux")
print("Ctrl+B then D to detach.", flush=True)
host = "home-ubuntu" if quick else input(f"Host [{default}]: " if default else "Host: ").strip() or default
if not re.fullmatch(r"(?:[A-Za-z0-9_][A-Za-z0-9_.-]*@)?[A-Za-z0-9][A-Za-z0-9_.-]*", host):
    raise SystemExit("Expected SSH alias or user@hostname")
session = r"""
set -eu
umask 077
export PATH="$HOME/.grok/bin:$PATH"
command -v grok >/dev/null || { echo 'Install Grok CLI on the Linux host.'; exit 1; }
# Keep the paging guide in tmux's existing status row. Leave custom session options alone.
hint=$(printf 'Fn+L \342\206\221  Fn+M \342\206\223  %%H:%%M')
tmux set-option -o -t cz-grok status-right "$hint" 2>/dev/null || :
if [ -f "$HOME/cz-kit/cztool.py" ]; then cd "$HOME/cz-kit"; fi
if [ ! -s "$HOME/.grok/auth.json" ] && [ -z "${XAI_API_KEY:-}" ]; then
    printf '\033[2J\033[H\033[1;34mREMOTE GROK\033[0m   %s\n\n' "$(hostname)"
    printf 'Sign in on your phone or PC.\n'
    printf 'Check the code before approving.\n\n'
    printf '[Enter] Get code   [Ctrl+C] Cancel\n'
    IFS= read -r _ || exit 0
    printf '\033[2J\033[H'
    test -s "$HOME/.grok/auth.json" || BROWSER=/usr/bin/true grok login --device-auth || {
        printf '\nLogin failed. Press Enter to close.\n'
        IFS= read -r _ || :
        exit 1
    }
fi
exec grok
"""
remote = (
    "command -v tmux >/dev/null || { echo 'Install tmux on the Linux host.'; exit 1; }\n"
    "exec tmux new-session -A -s cz-grok /bin/sh -c " + shlex.quote(session)
)
ssh = ["ssh", "-a", "-x", "-t", "-o", "ServerAliveInterval=15",
       "-o", "ServerAliveCountMax=2", "-o", "ConnectTimeout=12"]
if quick:
    ssh.extend(["-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes"])
    check = 'test -s "$HOME/.grok/auth.json" || test -n "$XAI_API_KEY" || exit 42\n'
    result = subprocess.call([*ssh, host, check + remote])
    if result != 42:
        sys.exit(result)
    if subprocess.call(["/usr/bin/python3", "-B", "/opt/cz-pocket/agent-login.py"]):
        sys.exit(0)
    remote = check + remote
os.execvp("ssh", [*ssh, host, remote])
