"""Read-only sampler checks on a disposable copied Python child, never a game.

The fake entry log below is a unit-test fixture. It does not attest any actual
TCLS handoff, NZ26 process, engine initialization or multiplayer state.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest

import sample_owned_image as sampler


@unittest.skipUnless(os.name == "nt", "Windows read-only image contract")
class ImageSamplerChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sampler.PROJECT_SANDBOX.mkdir(exist_ok=True)
        cls.tmp = tempfile.TemporaryDirectory(prefix="image-selftest-", dir=sampler.PROJECT_SANDBOX)
        cls.root = Path(cls.tmp.name)
        runtime = Path(sys.executable).resolve().parent
        cls.exe = cls.root / "TGame.exe"
        shutil.copy2(sys.executable, cls.exe)
        for source in runtime.glob("*.dll"):
            shutil.copy2(source, cls.root / source.name)
        environment = dict(os.environ, PYTHONHOME=str(runtime), PYTHONDONTWRITEBYTECODE="1")
        cls.child = subprocess.Popen([str(cls.exe), "-S", "-c", "import time; time.sleep(60)"],
                                     cwd=cls.root, env=environment,
                                     creationflags=subprocess.CREATE_NO_WINDOW)
        process = sampler.ReadOnlyProcess(cls.child.pid)
        try:
            cls.created = datetime.fromtimestamp(process.creation_time(), timezone.utc).isoformat()
            assert process.basic().InheritedFromUniqueProcessId == os.getpid()
        finally:
            process.close()
        cls.log = cls.root / "fake-entry-fixture.log"
        cls.log.write_text(f"game    : {cls.exe}\ngame pid={cls.child.pid} "
                           f"mapping=TCLS_SHAREDMEMEMORY{cls.child.pid} blob=4077B\n", encoding="utf8")

    @classmethod
    def tearDownClass(cls):
        try:
            if cls.child.poll() is None:
                cls.child.terminate()  # Popen holds the exact child handle.
            cls.child.wait(timeout=5)
        finally:
            cls.tmp.cleanup()

    def args(self, name, **changes):
        return SimpleNamespace(**(dict(pid=self.child.pid, parent_pid=os.getpid(),
                                       created_utc=self.created, expected_exe=self.exe,
                                       entry_log=self.log, output_root=self.root / name,
                                       sandbox_root=self.root) | changes))

    def test_real_copied_child_image(self):
        result = sampler.sample(self.args("positive"))
        self.assertTrue(result["passed"], result)
        self.assertTrue(result["identity_verified"])
        self.assertEqual(result["requested_access"], "PROCESS_QUERY_INFORMATION | PROCESS_VM_READ (0x410)")
        self.assertTrue(all(s["characteristics"] & 0x20000000 for s in result["sections"]))
        self.assertTrue(all(s["requested_bytes"] == s["readable_bytes"] for s in result["sections"]))
        self.assertIsNone(self.child.poll())

    def test_wrong_parent_stops_before_image_reads(self):
        result = sampler.sample(self.args("wrong-parent", parent_pid=os.getpid()+1))
        self.assertFalse(result["passed"])
        self.assertIn("PID/parent", result["error"])
        self.assertFalse(result["sections"])

    def test_recycled_pid_creation_mismatch_stops_before_image_reads(self):
        result = sampler.sample(self.args("wrong-time", created_utc="2000-01-01T00:00:00Z"))
        self.assertFalse(result["passed"])
        self.assertIn("creation time", result["error"])
        self.assertFalse(result["sections"])

    def test_wrong_mapping_is_rejected_before_output(self):
        bad = self.root / "bad-entry-fixture.log"
        bad.write_text(f"game    : {self.exe}\ngame pid=1 mapping=TCLS_SHAREDMEMEMORY1 blob=4077B\n")
        with self.assertRaisesRegex(ValueError, "attest"):
            sampler.sample(self.args("wrong-map", entry_log=bad))
        self.assertFalse((self.root / "wrong-map").exists())

    def test_output_escape_is_rejected_before_output(self):
        with self.assertRaisesRegex(ValueError, "sandbox"):
            sampler.sample(self.args("unused", output_root=self.root.parent / "escape"))

    def test_nonproject_sandbox_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "project"):
            sampler.sample(self.args("unused", sandbox_root=self.root.parent.parent))

    def test_malformed_pe_offsets_and_section_bounds_are_rejected(self):
        original = bytearray(self.exe.read_bytes()[:sampler.MAX_PE_HEADER])
        nt = struct.unpack_from("<I", original, 0x3c)[0]
        optional_size = struct.unpack_from("<H", original, nt + 20)[0]
        for mutate in (lambda b: struct.pack_into("<I", b, 0x3c, 0xffffffff),
                       lambda b: struct.pack_into("<H", b, nt + 6, 65535),
                       lambda b: struct.pack_into("<H", b, nt + 20, 65535),
                       lambda b: struct.pack_into("<I", b, nt + 24 + optional_size + 12, 0xffffffff)):
            malformed = bytearray(original)
            mutate(malformed)
            with self.assertRaises(ValueError):
                sampler.parse_pe(malformed)
        with self.assertRaisesRegex(ValueError, "truncated"):
            sampler.parse_pe(original[:64])


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ImageSamplerChecks)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {"project": "COOP26", "date": datetime.now(timezone.utc).isoformat(),
              "level": "Disposable copied Python process; no actual game process or TCLS handoff",
              "runner": "core/test_image_sampler.py", "python": sys.version.split()[0],
              "passed": result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped),
              "failed": len(result.failures)+len(result.errors), "skipped": len(result.skipped),
              "checks": ["owned x64 executable section read on copied test child",
                         "parent mismatch rejected before image read",
                         "creation mismatch rejected before image read",
                         "wrong attestation rejected before output",
                         "private output escape rejected", "nonproject sandbox rejected",
                         "malformed PE bounds rejected"],
              "game_sampling_verified": False, "native_world_verified": False,
              "two_client_pve_verified": False}
    sampler.atomic_json(Path(__file__).parent / "reports" / "image-sampler-verification.json", report)
    raise SystemExit(0 if result.wasSuccessful() else 1)
