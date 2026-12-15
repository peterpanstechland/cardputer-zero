"""Read-only diagnostics. The sample is static. No model invocation or credential reads."""
import re
import subprocess as sp
from pathlib import Path

def netdev(*args):
    result = sp.run(["/usr/sbin/ip", "-4", "route", *args], capture_output=True, text=True)
    device = re.search(r"\bdev (\w+)", result.stdout)
    name = device[1] if device else "offline"
    return {"ppp0": "4G", "wlan0": "Wi-Fi", "wg0": "WireGuard"}.get(name, name)

def check():
    ssh = ["ssh", "-a", "-x", "-n", "-T", "-o", "BatchMode=yes",
           "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=8"]
    config = sp.run([*ssh, "-G", "home-ubuntu"], capture_output=True, text=True)
    target = re.search(r"^hostname ([0-9.]+)$", config.stdout, re.M)
    route = netdev("get", target[1]) if target else "SSH"
    print("\033[1;34mAGENT CHECK\033[0m     home-ubuntu\n")
    print("  Internet   " + netdev("show", "default"))
    print("  Server     " + route, flush=True)
    probe = """
test -x "$HOME/.grok/bin/grok" && echo CLI
test -s "$HOME/.grok/auth.json" && echo LOGIN
test -r "$HOME/cz-kit/cztool.py" && echo KIT
tmux has-session -t '=cz-grok' 2>/dev/null && echo SESSION
exit 0
"""
    try:
        result = sp.run([*ssh, "home-ubuntu", probe], capture_output=True, text=True, timeout=14)
    except sp.TimeoutExpired:
        result = None
    if result and result.returncode == 0:
        flags = result.stdout.splitlines()
        print("  SSH        \033[32mConnected\033[0m")
        print("  Grok       " + ("Missing" if "CLI" not in flags else
                                 "Login saved" if "LOGIN" in flags else "Sign in with Alt+R"))
        print("  Session    " + ("Resume" if "SESSION" in flags else "New") + "  Alt+R")
        print("  Dev kit    " + ("Ready" if "KIT" in flags else "Missing") + "  Alt+I")
    else:
        print("  SSH        \033[31mOffline\033[0m  Check VPN / Alt+G")
    print("\n\033[1;34mSAVED MODEL REPLY\033[0m")
    print(Path(__file__).with_name("sample.txt").read_text().strip())

if __name__ == "__main__":
    check()
