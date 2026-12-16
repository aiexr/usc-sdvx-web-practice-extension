from pathlib import Path
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from fixture import create
from native import host


class HostTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        self.songs = self.root / "test songs"
        self.chart = create(self.songs)
        self.game = self.root / "usc-game"
        self.game.write_bytes(b"-practice-measures=")
        self.config = {"usc": str(self.game), "songs": str(self.songs)}
        self.msg = dict(action="play", song="1824", title="STAR☆Beat",
                        artist="PandaBoY feat. ななひら", difficulty="MXM", level=18, start=3, end=4)

    @patch("native.host.subprocess.Popen")
    def test_only_local_paths_and_inclusive_range(self, spawn):
        response = host.play(dict(self.msg, path="/wrong", usc="/wrong"), self.config)
        self.assertEqual(response, {"ok": True})
        self.assertEqual(spawn.call_args.args[0], [str(self.game), str(self.chart), "-practice-measures=3:4"])
        self.assertEqual(spawn.call_args.kwargs["cwd"], self.root)
        self.assertNotIn("shell", spawn.call_args.kwargs)

    @patch("native.host.subprocess.Popen")
    def test_invalid_and_out_of_bounds(self, spawn):
        for change in [dict(focus="yes"), dict(focus=1), dict(start=True), dict(start=5), dict(end=12), dict(level="18"),
                       dict(song="a"), dict(title=" "), dict(end=";echo"), dict(difficulty="???")]:
            self.assertIn("error", host.play(dict(self.msg, **change), self.config))
        spawn.assert_not_called()

    def test_mismatches(self):
        for change in [dict(level=17), dict(difficulty="EXH"), dict(artist="other"), dict(title="other")]:
            self.assertEqual(host.play(dict(self.msg, **change), self.config),
                             {"error": "Could not find chart in USC."})

    def test_legacy_encoding_and_duplicate(self):
        text = self.chart.read_text(encoding="utf-8-sig")
        self.chart.write_bytes(text.encode("cp932"))
        self.assertEqual(host.find_chart(self.songs, self.msg), self.chart)
        create(self.songs / "another")
        self.assertIn("Multiple", host.play(self.msg, self.config)["error"])

    def test_outside_symlink(self):
        external = self.chart.rename(self.root / "outside.ksh")
        try:
            self.chart.symlink_to(external)
        except OSError:
            self.skipTest("symlinks unavailable")
        self.assertIsNone(host.find_chart(self.songs, self.msg))

    def test_unsupported_binary(self):
        self.game.write_bytes(b"stock")
        self.assertIn("practice-enabled", host.play(self.msg, self.config)["error"])

    def test_framing(self):
        source = Path(host.__file__).read_bytes()
        (self.root / "host.py").write_bytes(source)
        (self.root / "config.json").write_text(json.dumps(self.config))
        data = json.dumps(dict(self.msg, title="Missing")).encode()
        output = subprocess.check_output([sys.executable, "-I", self.root / "host.py"],
                                         input=struct.pack("=I", len(data)) + data)
        self.assertEqual(struct.unpack("=I", output[:4])[0], len(output)-4)
        self.assertEqual(json.loads(output[4:]), {"error": "Could not find chart in USC."})
