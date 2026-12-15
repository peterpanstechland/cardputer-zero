import argparse
import io
import json
from pathlib import Path
import shlex
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import cztool


def unpack(path):
    raw = io.BytesIO(path.read_bytes())
    assert raw.read(8) == b"!<arch>\n"
    members = {}
    while header := raw.read(60):
        size = int(header[48:58])
        members[header[:16].strip().decode()] = raw.read(size)
        raw.read(size % 2)
    assert members["debian-binary"] == b"2.0\n"
    return tarfile.open(fileobj=io.BytesIO(members["data.tar.gz"]), mode="r:gz")


class TestPackage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.app = self.root / "test-app"
        cztool.scaffold(self.app)
        self.spec = self.app / "app.json"

    def build(self, **changes):
        spec = json.loads(self.spec.read_text())
        self.spec.write_text(json.dumps(dict(spec, **changes)))
        return cztool.build(self.app, self.root / "dist")

    def test_payload_and_permissions(self):
        (self.app / "secret.txt").write_text("not included")
        (self.app / "main.py").write_bytes(b"print(123)\r\n")
        package = self.build()
        self.assertEqual(self.build()[1], package[1])
        with unpack(package[0]) as tar:
            path = "./opt/cz-apps/test-app"
            self.assertTrue(tar.getmember(path+"/app").isdir())
            self.assertEqual(tar.getmember(path+"/run").mode, 0o755)
            self.assertEqual(tar.extractfile(path+"/app/main.py").read(), b"print(123)\n")
            self.assertNotIn("secret.txt", str(tar.getnames()))
        self.assertEqual(package[-1], ["python3"])

    def test_project_index(self):
        self.assertEqual(list(cztool.projects(self.root)), [("test-app", "1.0.0")])
        for bad in ('{}', 'not json', '[]', '{"id":"test-app","version":"1.0\\nfoo"}',
                    '{"id":"other","version":"1.0"}', '{"id":"test-app","version":2}'):
            self.spec.write_text(bad)
            self.assertEqual(list(cztool.projects(self.root)), [])

    def test_validation(self):
        for bad in [dict(id="../root"), dict(version="2.0\nBreaks: dpkg"),
                    dict(files=["../bad"]), dict(files=["main.py"]), dict(depends=["x;id"])]:
            self.spec.write_text(json.dumps(dict(id="tester", version="1.0", name="Demo", entry="main.py")))
            with self.assertRaises(ValueError):
                self.build(**bad)

    def test_arch(self):
        binary = self.app / "tool"
        binary.write_bytes(b"MZ" + bytes(22))
        with self.assertRaises(ValueError):
            self.build(entry="tool")
        binary.write_bytes(b"\x7fELF\x02\x01" + bytes(12) + b"\xb7\x00")
        self.assertTrue(self.build(entry="tool")[0].name.endswith("_arm64.deb"))

    def test_ssh_transport(self):
        package = self.build()
        remote = cztool.Device(argparse.Namespace(ssh="user@card"))
        calls = []

        def fake_run(cmd, **kwargs):
            self.assertEqual(cmd[0], "ssh")
            shell = shlex.split(cmd[-1])
            self.assertEqual(shell[:2], ["sh", "-c"])
            calls.append(shell[-1])
            if len(calls) == 1:
                self.assertIn("-T", cmd)
                self.assertEqual(kwargs["stdin"].read(), package[0].read_bytes())
                return subprocess.CompletedProcess(cmd, 0, b"/var/tmp/cztool.Ab12de34\n")
            self.assertIn("-t", cmd)
            self.assertIn(package[1], shell[2])
            self.assertIn("sudo dpkg --install ./tool.deb", shell[2])
            self.assertIn("trap ", shell[2])
            return subprocess.CompletedProcess(cmd, 0)

        with patch.object(cztool.subprocess, "run", side_effect=fake_run):
            remote.install(package)
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
