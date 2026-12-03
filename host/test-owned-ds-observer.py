"""Exercise the receive loop with an owned Python child on ephemeral loopback.

This is a synthetic fixture, not TGame/TCLS or a real room/native-driver test.
It never binds65008, launches the game, or uses another user's process.
"""
import ast
import ctypes
from ctypes import wintypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import queue
import socket
import subprocess
import sys
import threading
import time

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("coop26_receive_fixture", ROOT / "host/observe-owned-ds.py")
observer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observer)
CHILD = '''import json,socket,sys
s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.bind(('127.0.0.1',0));s.settimeout(.2)
print(json.dumps({'port':s.getsockname()[1]}),flush=True)
for line in sys.stdin:
 c=json.loads(line)
 if c.get('quit'):break
 s.sendto(b'COOP26 synthetic observer fixture',('127.0.0.1',c['port']))
 try:s.recvfrom(64);answered=True
 except socket.timeout:answered=False
 print(json.dumps({'answered':answered}),flush=True)
s.close()
'''


def created_epoch(pid):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        values = [wintypes.FILETIME() for _ in range(4)]
        if not kernel.GetProcessTimes(handle, *[ctypes.byref(value) for value in values]):
            raise ctypes.WinError(ctypes.get_last_error())
        return ((values[0].dwHighDateTime << 32) | values[0].dwLowDateTime) / 1e7 - 11644473600
    finally:
        kernel.CloseHandle(handle)


def main():
    folder = ROOT / "sandbox" / ("observer-fixture-" + str(time.time_ns()))
    folder.mkdir()
    events = queue.Queue()
    child = subprocess.Popen([sys.executable, "-u", "-c", CHILD], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             creationflags=subprocess.CREATE_NO_WINDOW, cwd=folder)
    def output():
        for line in child.stdout:
            events.put(json.loads(line))
    threading.Thread(target=output, daemon=True).start()
    game = None
    checks = []
    try:
        source_port = events.get(timeout=5)["port"]
        created = created_epoch(child.pid)
        exe = Path(sys.executable)
        attestation = folder / "synthetic-entry.log"
        attestation.write_text(f"game : {exe}\ngame pid={child.pid} mapping=TCLS_SHAREDMEMEMORY{child.pid} blob=1B\n", encoding="utf8")
        game = observer.QueryOnlyGame(child.pid, os.getpid(), created, exe, attestation)
        checks.append("Real child handle/path/parent/creation verification succeeded; attestation is explicitly synthetic")
        for label, parent, epoch in (("wrong parent", os.getpid()+1, created), ("wrong creation", os.getpid(), created+10)):
            try:
                wrong = observer.QueryOnlyGame(child.pid, parent, epoch, exe, attestation)
            except ValueError:
                checks.append(label + " rejected")
            else:
                wrong.close()
                raise AssertionError(label + " was accepted")
        for scenario in ("owned", "unknown source", "ambiguous owner"):
            receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            receiver.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            receiver.bind(("127.0.0.1", 0))
            port = receiver.getsockname()[1]
            assert port != 65008
            receiver.settimeout(.05)
            report = dict(attributed_packets=[], rejected_unattributed_count=0, tcp65008_changes=[])
            failures = []
            def table(tcp=False):
                rows = observer.owner_table(tcp)
                if scenario == "ambiguous owner" and not tcp:
                    row = next(row for row in rows if row[2] == child.pid and socket.ntohs(row[1] & 65535) == source_port)
                    rows.append((row[0], row[1], os.getpid()))
                return rows
            def loop():
                try:
                    observer.receive_window(receiver, game, child.pid, .8, report, lambda value: None, table)
                except BaseException as error:
                    failures.append(error)
                finally:
                    receiver.close()
            worker = threading.Thread(target=loop)
            started = time.monotonic()
            worker.start()
            if scenario == "unknown source":
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
                    sender.bind(("127.0.0.1", 0))
                    sender.settimeout(.2)
                    sender.sendto(b"unknown synthetic sender", ("127.0.0.1", port))
                    try:
                        sender.recvfrom(64)
                        raise AssertionError("Observer replied")
                    except socket.timeout:
                        pass
            else:
                child.stdin.write(json.dumps(dict(port=port)) + "\n")
                child.stdin.flush()
                assert events.get(timeout=3)["answered"] is False
            worker.join(timeout=3)
            assert not worker.is_alive() and not failures and time.monotonic()-started < 2
            if scenario == "owned":
                assert len(report["attributed_packets"]) == 1 and report["rejected_unattributed_count"] == 0
                packet = report["attributed_packets"][0]
                assert packet["sha256"] == hashlib.sha256(b"COOP26 synthetic observer fixture").hexdigest()
                assert set(packet) == {"seconds", "source_port", "bytes", "sha256", "classification"}
            else:
                assert not report["attributed_packets"] and report["rejected_unattributed_count"] == 1
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as rebound:
                rebound.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                rebound.bind(("127.0.0.1", port))
            checks.append(scenario + ": correct attribution/rejection, zero response, bounded exit and exclusive port reusable")
        tree = ast.parse((ROOT / "host/observe-owned-ds.py").read_text(encoding="utf8"))
        assert not any(isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute)
                       and node.func.attr in ("send","sendto","sendall","connect","connect_ex","listen","accept")
                       for node in ast.walk(tree))
        checks.append("Production observer AST contains no sends, connections or TCP listener")
    finally:
        if game is not None:
            game.close()
        if child.poll() is None:
            child.stdin.write('{"quit":true}\n')
            child.stdin.flush()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=3)
        assert child.poll() is not None
    result = dict(project="COOP26", level="Synthetic owned-process loopback fixture; no game or65008 bind", passed=True,
                  production_source_sha256=hashlib.sha256((ROOT/"host/observe-owned-ds.py").read_bytes()).hexdigest(),
                  checks=checks, synthetic_child_exited=True, production65008_bound=False,
                  limitations=["The fixture entry mapping text is synthetic; real game attestation remains a runtime check.",
                               "An extra owner row is deliberately injected into the otherwise real Windows table for the ambiguity rejection case.",
                               "This verifies receive-loop ownership/privacy/noresponse/timeout mechanics, not native game packets or engine behavior."])
    (ROOT / "reports/owned-ds-observer-fixture.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(dict(passed=True, checks=len(checks), child_exited=True, production65008_bound=False)))


if __name__ == "__main__":
    main()
