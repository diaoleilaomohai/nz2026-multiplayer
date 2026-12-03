"""Windows support checks. These tests do not establish game multiplayer."""
from pathlib import Path
import os
import socket
import subprocess
import sys
import tempfile
import unittest

import probe_engine_command as helper


@unittest.skipUnless(os.name == "nt", "Windows API contract")
class WindowsSupport(unittest.TestCase):
    def test_windows_command_preserves_quoted_log_path(self):
        command = 'server AD34-Capital_340_Main?Port=55108 -abslog="D:/a b/native.log"'
        self.assertEqual(helper.windows_arguments(command),
                         ["server", "AD34-Capital_340_Main?Port=55108", "-abslog=D:/a b/native.log"])

    def test_live_udp_owner_and_release(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
            udp.bind(("127.0.0.1", 0))
            port = udp.getsockname()[1]
            self.assertIn(os.getpid(), helper.udp_owners(port))
        self.assertNotIn(os.getpid(), helper.udp_owners(port))

    def test_only_verified_child_handle_is_terminated(self):
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        handle = None
        try:
            handle = helper.game_child(os.getpid(), Path(sys.executable))
            self.assertIsNotNone(handle)
            self.assertEqual(handle.pid, child.pid)
            self.assertTrue(handle.alive())
            handle.terminate()
            child.wait(timeout=5)
            self.assertFalse(handle.alive())
            self.assertTrue(helper.process_alive(os.getpid()))
        finally:
            if handle:
                handle.close()
            if child.poll() is None:
                child.terminate()
                child.wait(timeout=5)

    def test_map_start_and_command_echo_are_insufficient(self):
        evidence = helper.log_evidence(
            "Command line: AD34-Capital_340_Main listen port 55108\n"
            "Log: LoadMap: AD34-Capital_340_Main", "AD34-Capital_340_Main")
        self.assertFalse(evidence["map_loaded"])
        self.assertFalse(evidence["network"])
        completed = helper.log_evidence(
            "Log: Bringing AD34-Capital_340_Main.TheWorld up for play (1) at 2026.12.03\n"
            "Log: IpNetDriver listening on port 55108", "AD34-Capital_340_Main")
        self.assertTrue(completed["map_loaded"])
        self.assertTrue(completed["network"])

    def test_handoff_fallback_requires_exact_path_and_pid(self):
        exe = Path(sys.executable).resolve()
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "entry.log"
            log.write_text(f"game    : {exe}\ngame pid=123 mapping=TCLS_SHAREDMEMEMORY123 blob=4077B\n", encoding="utf8")
            self.assertTrue(helper.entry_attests(log, exe, 123))
            self.assertFalse(helper.entry_attests(log, exe, 124))
            self.assertFalse(helper.entry_attests(log, exe.with_name("other.exe"), 123))


if __name__ == "__main__":
    unittest.main(verbosity=2)
