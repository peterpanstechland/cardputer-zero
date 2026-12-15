"""Read-only system monitor. No network, no extra Python dependencies."""
from pathlib import Path
from shutil import disk_usage
from subprocess import run


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return "-"


mem = {}
for line in read("/proc/meminfo").splitlines():
    if ":" in line:
        key, value = line.split(":", 1)
        mem[key] = int(value.split()[0]) // 1024
disk = disk_usage("/")
battery = "/sys/class/power_supply/bq27220-0/"
print("\033[1;34mCARD STATUS\033[0m     Cardputer Zero\n")
print(f"  RAM available    {mem['MemAvailable']} / {mem['MemTotal']} MiB")
print(f"  Swap free        {mem['SwapFree']} / {mem['SwapTotal']} MiB")
print(f"  Disk free        {disk.free / 2**30:.1f} / {disk.total / 2**30:.1f} GiB")
print(f"  Wi-Fi            {read('/sys/class/net/wlan0/operstate')}")
query = run(["/usr/sbin/ip", "-4", "-o", "addr", "show", "dev", "wlan0"],
            capture_output=True, text=True)
if query.stdout.strip():
    print(f"  Wi-Fi IP         {query.stdout.split()[3].split('/')[0]}")
print(f"  Battery          {read(battery+'capacity')}% {read(battery+'status')}")
