"""Build small Debian packages for Cardputer Zero on Windows or Linux. Python 3.10+."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tarfile

ID = r"[a-z][a-z0-9-]{0,39}"
DEB_NAME = r"[a-z0-9][a-z0-9.+-]+"
VERSION = r"[0-9]+(?:\.[0-9]+){1,3}"
PREFIX = "cz-tool-"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_id(name):
    require(re.fullmatch(ID, name), "Use a short lowercase ID, e.g. my-tool")
    return name


def scaffold(folder):
    app_id = validate_id(folder.name)
    folder.mkdir(parents=True, exist_ok=False)
    spec = dict(id=app_id, name=app_id.replace("-", " ").title(),
                version="1.0.0", entry="main.py")
    (folder / "app.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    (folder / "main.py").write_text('print("Hello, Cardputer Zero!")\n', encoding="utf-8")
    print(f"Created {folder}/app.json and main.py")


def projects(root):
    """List addressable project IDs and versions, without running project code."""
    root = root.resolve()
    for folder in sorted(root.iterdir()):
        if not re.fullmatch(ID, folder.name):
            continue
        manifest = folder / "app.json"
        try:
            if not manifest.is_file() or not manifest.resolve().is_relative_to(root):
                continue
            spec = json.loads(manifest.read_text(encoding="utf-8-sig"))
            if spec["id"] == folder.name and re.fullmatch(VERSION, spec["version"]):
                yield folder.name, spec["version"]
        except (OSError, RuntimeError, ValueError, TypeError, KeyError):
            continue


def tar_gz(files):
    """Root-owned, reproducible tar. Entries are (relative path, bytes, mode)."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.GNU_FORMAT) as tar:
        # dpkg unpacks in archive order. All parent directories must precede files.
        parents = set()
        for name, _, _ in files:
            parts = name.split("/")
            parents.update("/".join(parts[:i]) for i in range(1, len(parts)))
        for directory in sorted(parents):
            info = tarfile.TarInfo("./" + directory + "/")
            info.type = tarfile.DIRTYPE
            info.mode = 0o755
            info.uname = info.gname = "root"
            tar.addfile(info)
        for name, content, mode in files:
            info = tarfile.TarInfo("./" + name)
            info.uid = info.gid = info.mtime = 0
            info.uname = info.gname = "root"
            info.size = len(content)
            info.mode = mode
            tar.addfile(info, io.BytesIO(content))
    # GzipFile uses the same platform byte on Python 3.12 and 3.13.
    compressed = io.BytesIO()
    with gzip.GzipFile(fileobj=compressed, mode="wb", compresslevel=6, mtime=0) as output:
        output.write(buf.getbuffer())
    return compressed.getvalue()


def write_member(out, name, data):
    # The .deb container uses three short, even-aligned ar members.
    header = f"{name:<16}{0:<12}{0:<6}{0:<6}{'100644':<8}{len(data):<10}"
    out.write(header.encode("ascii") + bytes([96, 10]))
    out.write(data)
    if len(data) % 2:
        out.write(b"\n")


def read_payload(folder, filename):
    parts = filename.split("/")
    require(all(re.fullmatch(r"[A-Za-z0-9_+-][A-Za-z0-9_+.-]*", p) for p in parts),
            f"Use simple relative paths with / separators: {filename!r}")
    path = folder
    for part in parts:
        path = path / part
        require(not path.is_symlink(), f"Symlink not allowed: {filename}")
    require(path.resolve().is_relative_to(folder) and path.is_file(),
            f"Missing file or outside project: {filename}")
    content = path.read_bytes()
    if filename.endswith((".py", ".sh")):
        content = content.removeprefix(b"\xef\xbb\xbf").replace(b"\r\n", b"\n")
    return content


def is_arm64(data):
    return data[:6] == b"\x7fELF\x02\x01" and data[18:20] == b"\xb7\x00"


def build(folder, outdir):
    folder = folder.resolve()
    spec = json.loads((folder / "app.json").read_text(encoding="utf-8-sig"))
    require(isinstance(spec, dict), "app.json must be an object")
    allowed = {"id", "version", "name", "entry", "files", "depends", "gui"}
    require(not (set(spec) - allowed), f"Unknown fields: {set(spec) - allowed}")
    app_id = validate_id(spec["id"])
    pkg = PREFIX + app_id
    title, version, entry = spec["name"], spec["version"], spec["entry"]
    require(isinstance(title, str) and title.isprintable() and
            1 <= len(title) <= 25 and title == title.strip(), "Invalid name (1-25 characters)")
    require(re.fullmatch(VERSION, version), "Version must be numeric, e.g. 1.0.0")
    deps, extras = spec.get("depends", []), spec.get("files", [])
    require(isinstance(deps, list) and all(re.fullmatch(DEB_NAME, d) for d in deps),
            "depends must be a list of Debian package names")
    require(isinstance(extras, list) and isinstance(spec.get("gui", False), bool),
            "Use a list for files and a boolean for gui")
    names = [entry, *extras]
    require(len(set(names)) == len(names), "Duplicate payload path")
    root = f"opt/cz-apps/{app_id}"
    arch, items = "all", []
    for name in names:
        data = read_payload(folder, name)
        if data.startswith(b"\x7fELF"):
            require(is_arm64(data), f"{name} is not Linux ARM64")
            arch = "arm64"
        items.append((f"{root}/app/{name}", data, 0o755 if is_arm64(data) else 0o644))
    if entry.endswith(".py"):
        command = "/usr/bin/python3 -B "
        deps.append("python3")
    elif entry.endswith(".sh"):
        command = "/bin/sh "
    else:
        require(is_arm64(items[0][1]), "Entry must be .py, .sh or a Linux ARM64 ELF binary")
        command = ""
    launcher = f'#!/bin/sh\nset -eu\ncd /{root}/app\nexec {command}./{entry} "$@"\n'
    items += [(f"{root}/run", launcher.encode(), 0o755),
              (f"{root}/title", (title + "\n").encode(), 0o644)]
    if spec.get("gui"):
        items.append((f"{root}/gui", b"wayland\n", 0o644))
    deps = sorted(set(deps))
    control = (f"Package: {pkg}\nVersion: {version}\nArchitecture: {arch}\n"
               "Section: utils\nPriority: optional\nMaintainer: Cardputer <local@localhost>\n"
               f"Description: {title} for Cardputer Zero\n")
    if deps:
        control += "Depends: " + ", ".join(deps) + "\n"
    outdir.mkdir(parents=True, exist_ok=True)
    target = outdir / f"{pkg}_{version}_{arch}.deb"
    with target.open("wb") as out:
        out.write(b"!<arch>\n")
        write_member(out, "debian-binary", b"2.0\n")
        write_member(out, "control.tar.gz", tar_gz([("control", control.encode(), 0o644)]))
        write_member(out, "data.tar.gz", tar_gz(items))
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    print(f"{target}  SHA256 {digest}", flush=True)
    return target, digest, pkg, version, deps


class Device:
    def __init__(self, args):
        self.host = args.ssh
        self.dpkg = "sudo dpkg" if self.host else "dpkg"
        if self.host:
            require(re.fullmatch(r"(?:[a-zA-Z0-9_][a-zA-Z0-9_.-]*@)?[a-zA-Z0-9][a-zA-Z0-9_.-]*", self.host),
                    "Expected SSH alias or user@host. Use ~/.ssh/config for custom ports.")
            print(f"SSH: {self.host}", flush=True)
            return
        serial = args.serial
        if not serial:
            devices = subprocess.check_output(["adb", "devices"], text=True).splitlines()
            matches = [row.split()[0] for row in devices
                       if row.startswith("CardputerZero-") and row.split()[1:] == ["device"]]
            require(len(matches) == 1, "Connect one Cardputer Zero or pass --serial SERIAL")
            serial = matches[0]
        self.adb = ["adb", "-s", serial]
        print(f"USB: {serial}", flush=True)
        self.shell('test "$(id -u)" = 0 && test "$(dpkg --print-architecture)" = arm64 '
                   '&& test -x /opt/cz-pocket/pocket || { echo "Expected the adapted Cardputer OS with root ADB" >&2; exit 1; }')

    def shell(self, script, capture=False, admin=False, payload=None):
        if self.host:
            check = ('test "$(dpkg --print-architecture)" = arm64 && '
                     'test -x /opt/cz-pocket/pocket || { echo "Expected Cardputer Zero" >&2; exit 1; }\n')
            script = "set -eu\numask 022\n" + check + script
            result = subprocess.run(["ssh", "-a", "-x", "-t" if admin else "-T",
                                     self.host, "sh -c " + shlex.quote(script)],
                                    stdin=payload, stdout=subprocess.PIPE if capture else None, check=True)
            return result.stdout.decode().strip() if capture else None
        # The vendor adbd exports an Android TMPDIR that Debian does not have.
        setup = "set -eu\numask 022\nexport TMPDIR=/var/tmp PATH=/usr/sbin:/usr/bin:/sbin:/bin\n"
        result = subprocess.run([*self.adb, "shell", "-T", "sh", "-s"],
                                input=(setup + script + "\n").encode(),
                                stdout=subprocess.PIPE if capture else None, check=True)
        return result.stdout.decode("utf-8").strip() if capture else None

    def install(self, package):
        file, digest, pkg, version, deps = package
        stage = "umask 077; mktemp -d /var/tmp/cztool.XXXXXXXX"
        if self.host:
            # Stream the binary with no pseudo-terminal. The second connection
            # has a TTY for sudo. Neither password is handled by Python.
            with file.open("rb") as data:
                tmp = self.shell(f'dir=$({stage})\ncat > "$dir/tool.deb"\necho "$dir"',
                                 capture=True, payload=data)
        else:
            tmp = self.shell(stage, True)
        require(re.fullmatch(r"/var/tmp/cztool\.[a-zA-Z0-9]{8}", tmp), "Bad staging path")
        cleanup = f'if [ -f {tmp}/tool.deb ]; then unlink {tmp}/tool.deb; fi; rmdir {tmp}'
        try:
            if not self.host:
                subprocess.run([*self.adb, "push", str(file), tmp + "/tool.deb"], check=True)
            on_exit = f"trap '{cleanup}' EXIT" if self.host else ""
            self.shell(f"""{on_exit}
cd {tmp}
echo '{digest}  tool.deb' | sha256sum -c -
test "$(dpkg-deb -f tool.deb Package)" = {pkg}
test "$(dpkg-deb -f tool.deb Version)" = {version}
for dep in {' '.join(deps)}; do
    status=$(dpkg-query -W -f='${{Status}}' "$dep" 2>/dev/null || :)
    case "$status" in *" ok installed") ;; *) echo "Missing Debian package: $dep" >&2; exit 1 ;; esac
done
old=$(dpkg-query -W -f='${{Version}}' {pkg} 2>/dev/null || :)
if [ -n "$old" ] && dpkg --compare-versions "$old" gt {version}; then
    echo "Refusing downgrade from $old" >&2
    exit 1
fi
{self.dpkg} --no-act --install ./tool.deb
{self.dpkg} --install ./tool.deb
dpkg-query -W {pkg}""", admin=True)
        finally:
            if not self.host:
                self.shell(cleanup)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    transport = cli.add_mutually_exclusive_group()
    transport.add_argument("--serial", help="ADB device serial, normally auto-detected")
    transport.add_argument("--ssh", help="Deploy to a Cardputer over Wi-Fi: user@host or SSH alias")
    cli.add_argument("--out", default=Path("dist"), type=Path)
    cmds = cli.add_subparsers(required=True, dest="cmd")
    for name in ("new", "build", "install"):
        cmds.add_parser(name).add_argument("project", type=Path)
    cmds.add_parser("remove").add_argument("id")
    cmds.add_parser("list")
    cmds.add_parser("projects", help="List projects in the current kit directory")
    args = cli.parse_args()
    if args.cmd == "new":
        scaffold(args.project)
    elif args.cmd == "projects":
        for project, version in projects(Path.cwd()):
            print(project, version)
    elif args.cmd in ("build", "install"):
        package = build(args.project, args.out)
        if args.cmd == "install":
            Device(args).install(package)
    elif args.cmd == "remove":
        pkg = PREFIX + validate_id(args.id)
        device = Device(args)
        device.shell(f"{device.dpkg} --no-act --remove {pkg}\n{device.dpkg} --remove {pkg}", admin=True)
    else:
        Device(args).shell("/opt/cz-pocket/pocket list")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"cztool: {error}")
