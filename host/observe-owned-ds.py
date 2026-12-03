"""Receive, never answer, the owned experiment game's localhost65008 UDP.

Only time/length/SHA256 are retained after UDP owner-PID attribution. Unknown
senders are counted and discarded without recording endpoint or payload metadata.
TCP inspection is restricted to this PID's localhost65008 connection states.
"""
import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import socket
import struct
import sys
import time

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core"))
from probe_engine_command import atomic_json, entry_attests

PORT = 65008
HOST = "127.0.0.1"


def owner_table(tcp=False):
    library = ctypes.WinDLL("iphlpapi", use_last_error=True)
    method = library.GetExtendedTcpTable if tcp else library.GetExtendedUdpTable
    method.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.ULONG), wintypes.BOOL,
                       wintypes.ULONG, ctypes.c_int, wintypes.ULONG]
    method.restype = wintypes.ULONG
    size = wintypes.ULONG()
    result = method(None, ctypes.byref(size), False, socket.AF_INET, 5 if tcp else 1, 0)
    if result not in (0, 122):
        raise OSError(result, "Owner table size query failed")
    for _ in range(3):
        if not 4 <= size.value <= 16 * 1024 * 1024:
            raise ValueError("Unbounded owner table")
        buffer = ctypes.create_string_buffer(size.value)
        result = method(buffer, ctypes.byref(size), False, socket.AF_INET, 5 if tcp else 1, 0)
        if result == 122:
            continue
        if result:
            raise OSError(result, "Owner table query failed")
        data = buffer.raw
        count = struct.unpack_from("<I", data)[0]
        width = 24 if tcp else 12
        if 4 + count * width > len(data):
            raise ValueError("Truncated owner table")
        return [struct.unpack_from("<" + ("6I" if tcp else "3I"), data, 4 + width*i) for i in range(count)]
    raise RuntimeError("Owner table changed repeatedly")


def address(value):
    return socket.inet_ntoa(struct.pack("<I", value))


class QueryOnlyGame:
    def __init__(self, pid, parent_pid, expected_created, executable, entry_log):
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.kernel.OpenProcess.restype = wintypes.HANDLE
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
        self.kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        self.kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        self.handle = self.kernel.OpenProcess(0x1000, False, pid)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            created, exited, kernel_time, user_time = [wintypes.FILETIME() for _ in range(4)]
            if not self.kernel.GetProcessTimes(self.handle, ctypes.byref(created), ctypes.byref(exited), ctypes.byref(kernel_time), ctypes.byref(user_time)):
                raise ctypes.WinError(ctypes.get_last_error())
            epoch = ((created.dwHighDateTime << 32) | created.dwLowDateTime) / 1e7 - 11644473600
            if abs(epoch - expected_created) >= .001:
                raise ValueError("Held game's creation time changed")
            class ProcessEntry(ctypes.Structure):
                _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                            ("pid", wintypes.DWORD), ("heap", ctypes.c_size_t),
                            ("module", wintypes.DWORD), ("threads", wintypes.DWORD),
                            ("parent", wintypes.DWORD), ("priority", wintypes.LONG),
                            ("flags", wintypes.DWORD), ("name", wintypes.WCHAR * 260)]
            self.kernel.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
            self.kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
            self.kernel.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessEntry)]
            self.kernel.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessEntry)]
            snapshot = self.kernel.CreateToolhelp32Snapshot(2, 0)
            if snapshot == ctypes.c_void_p(-1).value:
                raise ctypes.WinError(ctypes.get_last_error())
            matched = False
            try:
                row = ProcessEntry(dwSize=ctypes.sizeof(ProcessEntry))
                valid = self.kernel.Process32FirstW(snapshot, ctypes.byref(row))
                while valid:
                    if row.pid == pid:
                        matched = row.parent == parent_pid and row.name.casefold() == executable.name.casefold()
                        break
                    valid = self.kernel.Process32NextW(snapshot, ctypes.byref(row))
            finally:
                self.kernel.CloseHandle(snapshot)
            if not matched or not entry_attests(entry_log, executable, pid):
                raise ValueError("Current entry mapping/parent does not attest this game")
            visible_path = ctypes.create_unicode_buffer(32768)
            length = wintypes.DWORD(len(visible_path))
            visible = self.kernel.QueryFullProcessImageNameW(self.handle, 0, visible_path, ctypes.byref(length))
            if visible and Path(visible_path.value).resolve() != executable.resolve():
                raise ValueError("Held image differs from workspace copy")
            if not self.alive():
                raise ValueError("Held game already exited")
            self.identity = dict(pid=pid, parent_pid=parent_pid, created_epoch=epoch,
                                 image_path_visible=bool(visible), entry_mapping_verified=True,
                                 query_access="PROCESS_QUERY_LIMITED_INFORMATION only", process_handle_held=True)
        except BaseException:
            self.close()
            raise

    def alive(self):
        code = wintypes.DWORD()
        if not self.kernel.GetExitCodeProcess(self.handle, ctypes.byref(code)):
            raise ctypes.WinError(ctypes.get_last_error())
        return code.value == 259

    def close(self):
        if self.handle:
            self.kernel.CloseHandle(self.handle)
            self.handle = None


def receive_window(receiver, game, pid, seconds, report, save, table_query=owner_table):
    """Small receive loop, separately testable with owned synthetic processes.

    The production caller fixes65008, verifies the exact TGame identity and
    smoke host first. Tests may supply an ephemeral socket and table fixture.
    """
    start = time.monotonic()
    report["receive_started_utc"] = datetime.now(timezone.utc).isoformat()
    deadline = start + seconds
    next_tcp = last_save = 0
    last_tcp = None
    while time.monotonic() < deadline and game.alive():
        now = time.monotonic()
        if now >= next_tcp:
            matches = sorted({(socket.ntohs(row[2] & 0xffff), row[0]) for row in table_query(True)
                              if row[5] == pid and address(row[3]) == HOST
                              and socket.ntohs(row[4] & 0xffff) == PORT})
            if matches != last_tcp:
                report["tcp65008_changes"].append(dict(seconds=round(now-start,3), connections=matches))
                last_tcp = matches
            next_tcp = now + 1
        try:
            packet, source = receiver.recvfrom(65535)
        except socket.timeout:
            packet = None
        if packet is not None:
            matches = [row for row in table_query() if socket.ntohs(row[1] & 0xffff) == source[1]
                       and address(row[0]) in (HOST, "0.0.0.0")]
            if source[0] != HOST or len(matches) != 1 or matches[0][2] != pid or not game.alive():
                report["rejected_unattributed_count"] += 1
            else:
                report["attributed_packets"].append(dict(seconds=round(time.monotonic()-start,3),
                                                         source_port=source[1], bytes=len(packet),
                                                         sha256=hashlib.sha256(packet).hexdigest(),
                                                         classification="unclassified"))
            del packet
            if len(report["attributed_packets"]) >= 4096:
                report["packet_limit_reached"] = True
                break
        if now - last_save >= 1:
            save(report)
            last_save = now


def observe(args):
    sandbox = ROOT / "sandbox/host-pve-01"
    expected = sandbox / "Client/Binaries/Win64/TGame.exe"
    for path in (args.entry_log, args.output):
        if not path.resolve().is_relative_to(sandbox.resolve()):
            raise ValueError("Attestation and output must stay in the private instance")
    if args.output.exists():
        raise ValueError("Observer requires a fresh output path")
    if not 1 <= args.seconds <= 600:
        raise ValueError("Observer duration must be within600seconds")
    report = dict(project="COOP26", level="Receive-only endpoint evidence, never DS or PVE readiness",
                  started_utc=datetime.now(timezone.utc).isoformat(), observer_pid=os.getpid(),
                  bind=f"{HOST}:{PORT}", expected_room_ds=f"{HOST}:{PORT}", payload_stored=False,
                  sends_performed=0, tcp_listener=False, identity_verified=False,
                  attributed_packets=[], rejected_unattributed_count=0, tcp65008_changes=[], stopped=False)
    report["experiment_limitation"] = "Binding changes UDP65008 from a closed port to a silent receiver. This can change ICMP or retry behavior; timeout changes alone cannot establish causality."
    report["negative_evidence_limit"] = "Only IPv4 localhost65008 during this bind is observed. One-second TCP state sampling can miss short connect/RST attempts; zero rows does not exclude TCP attempts."
    game = receiver = None
    start = time.monotonic()
    try:
        created = datetime.fromisoformat(args.created_utc.replace("Z", "+00:00")).timestamp()
        game = QueryOnlyGame(args.pid, args.parent_pid, created, expected, args.entry_log)
        report.update(identity=game.identity, identity_verified=True)
        host_state = json.loads((sandbox / "host-state.json").read_text(encoding="utf-8-sig"))
        if host_state["pid"] != args.host_pid or host_state["host_address"] != HOST or not host_state["local_match_smoke"]:
            raise ValueError("Observer requires this exact loopback single-owner smoke host")
        if hashlib.sha256((sandbox / "Server/nzserver-gm.exe").read_bytes()).hexdigest() != "4ab06df2ad48ba515019cb9bdd702f2fb8168f637a42a0c5512e5d97848fe709":
            raise ValueError("Reviewed smoke65008 server binary changed")
        # Reject any pre-existing bind, including wildcard ownership. Windows
        # SO_EXCLUSIVEADDRUSE and no REUSEADDR close the subsequent bind race.
        if any(socket.ntohs(row[1] & 0xffff) == PORT for row in owner_table()):
            raise ValueError("UDP65008 is already owned; observer will not share it")
        receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        receiver.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        receiver.bind((HOST, PORT))
        receiver.settimeout(.25)
        report["bound"] = True
        receive_window(receiver, game, args.pid, args.seconds, report, lambda current: atomic_json(args.output, current))
        report["stopped"] = True
    except BaseException as error:
        report["error"] = str(error)
        raise
    finally:
        if receiver is not None:
            receiver.close()
        if game is not None:
            game.close()
        report.update(finished_utc=datetime.now(timezone.utc).isoformat(), elapsed_seconds=round(time.monotonic()-start,3),
                      socket_closed=True, held_handle_closed=True)
        atomic_json(args.output, report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--parent-pid", type=int, required=True)
    parser.add_argument("--host-pid", type=int, required=True)
    parser.add_argument("--created-utc", required=True)
    parser.add_argument("--entry-log", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seconds", type=int, default=540)
    observe(parser.parse_args())
