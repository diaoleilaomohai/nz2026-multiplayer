"""Native NZ26 world helper compatible with the shipped Go DS allocator.

This restores a missing helper interface. It deliberately does not mark a world
ready from a timer or a bound relay socket: the game process must own the UDP
port and produce both map-load and network-listen evidence.
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time


def atomic_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def windows_arguments(command: str) -> list[str]:
    shell = ctypes.WinDLL("shell32", use_last_error=True)
    shell.CommandLineToArgvW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_int)]
    shell.CommandLineToArgvW.restype = ctypes.POINTER(wintypes.LPWSTR)
    count = ctypes.c_int()
    result = shell.CommandLineToArgvW(command, ctypes.byref(count))
    if not result:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return [result[i] for i in range(count.value)]
    finally:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.LocalFree.argtypes = [wintypes.HLOCAL]
        kernel.LocalFree(result)


def udp_owners(port: int) -> set[int]:
    """Return Windows IPv4 UDP owners without creating a substitute socket."""
    iphlp = ctypes.WinDLL("iphlpapi", use_last_error=True)
    iphlp.GetExtendedUdpTable.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.ULONG),
                                         wintypes.BOOL, wintypes.ULONG, ctypes.c_int,
                                         wintypes.ULONG]
    iphlp.GetExtendedUdpTable.restype = wintypes.ULONG
    size = wintypes.ULONG(0)
    result = iphlp.GetExtendedUdpTable(None, ctypes.byref(size), False, socket.AF_INET, 1, 0)
    if result not in (0, 122):
        raise OSError(result, "GetExtendedUdpTable size query failed")
    table = ctypes.create_string_buffer(size.value)
    result = iphlp.GetExtendedUdpTable(table, ctypes.byref(size), False, socket.AF_INET, 1, 0)
    if result:
        raise OSError(result, "GetExtendedUdpTable failed")
    import struct
    count = struct.unpack_from("<I", table.raw)[0]
    owners = set()
    for i in range(count):
        _, raw_port, pid = struct.unpack_from("<III", table.raw, 4 + 12 * i)
        if socket.ntohs(raw_port & 0xFFFF) == port:
            owners.add(pid)
    return owners


def process_alive(pid: int) -> bool:
    if not pid:
        return True
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return False
    try:
        code = wintypes.DWORD()
        return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259
    finally:
        kernel.CloseHandle(handle)


class OwnedGame:
    """Hold a verified child handle so cleanup cannot act on a recycled PID."""
    def __init__(self, pid: int, exe: Path, *, trusted_handoff=False, started_epoch=None):
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.kernel.OpenProcess.restype = wintypes.HANDLE
        self.kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD,
                                                         wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        self.kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        self.kernel.GetProcessTimes.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.FILETIME),
                                               ctypes.POINTER(wintypes.FILETIME),
                                               ctypes.POINTER(wintypes.FILETIME), ctypes.POINTER(wintypes.FILETIME)]
        self.kernel.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
        self.kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.handle = self.kernel.OpenProcess(0x1000 | 0x0001 | 0x100000, False, pid)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())
        name = ctypes.create_unicode_buffer(32768)
        size = wintypes.DWORD(len(name))
        visible = self.kernel.QueryFullProcessImageNameW(self.handle, 0, name, ctypes.byref(size))
        self.path_visible = bool(visible)
        if not visible and not trusted_handoff:
            self.close()
            raise ctypes.WinError(ctypes.get_last_error())
        if visible and Path(name.value).resolve() != exe.resolve():
            self.close()
            raise RuntimeError("Entry child image differs from the isolated game executable")
        creation, exit_time, kernel_time, user_time = [wintypes.FILETIME() for _ in range(4)]
        if not self.kernel.GetProcessTimes(self.handle, ctypes.byref(creation), ctypes.byref(exit_time),
                                           ctypes.byref(kernel_time), ctypes.byref(user_time)):
            self.close()
            raise ctypes.WinError(ctypes.get_last_error())
        self.created_epoch = ((creation.dwHighDateTime << 32) | creation.dwLowDateTime) / 10000000 - 11644473600
        if started_epoch is not None and not started_epoch - 1 <= self.created_epoch <= time.time() + 1:
            self.close()
            raise RuntimeError("Entry child creation time is outside this launch")
        self.identity_method = ("image_path_and_parent" if visible else
                                "current_entry_handoff_parent_name_creation_time")
        self.pid = pid

    def alive(self):
        code = wintypes.DWORD()
        return bool(self.kernel.GetExitCodeProcess(self.handle, ctypes.byref(code))) and code.value == 259

    def terminate(self):
        if self.alive() and not self.kernel.TerminateProcess(self.handle, 1):
            raise ctypes.WinError(ctypes.get_last_error())
        if self.kernel.WaitForSingleObject(self.handle, 5000) != 0:
            raise RuntimeError("Owned game did not confirm exit within 5 seconds")

    def close(self):
        if self.handle:
            self.kernel.CloseHandle(self.handle)
            self.handle = None


def entry_attests(log_path: Path | None, exe: Path, pid: int) -> bool:
    if log_path is None:
        return False
    text = read_log(log_path)
    paths = re.findall(r"(?m)^game\s+:\s*(.*?)\s*$", text)
    if not any(Path(value).resolve() == exe.resolve() for value in paths):
        return False
    return re.search(rf"(?m)^game pid={pid} mapping=TCLS_SHAREDMEMEMORY{pid} blob=\d+B\s*$", text) is not None


def game_child(entry_pid: int, exe: Path, *, entry_log=None, started_epoch=None) -> OwnedGame | None:
    class ProcessEntry(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                    ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                    ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                    ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", wintypes.LONG),
                    ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260)]
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessEntry)]
    kernel.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessEntry)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    snapshot = kernel.CreateToolhelp32Snapshot(2, 0)
    if snapshot == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        row = ProcessEntry(dwSize=ctypes.sizeof(ProcessEntry))
        valid = kernel.Process32FirstW(snapshot, ctypes.byref(row))
        while valid:
            if row.th32ParentProcessID == entry_pid and row.szExeFile.casefold() == exe.name.casefold():
                try:
                    return OwnedGame(row.th32ProcessID, exe,
                                     trusted_handoff=entry_attests(entry_log, exe, row.th32ProcessID),
                                     started_epoch=started_epoch)
                except OSError:
                    pass  # Child can exit between the snapshot and OpenProcess.
            valid = kernel.Process32NextW(snapshot, ctypes.byref(row))
    finally:
        kernel.CloseHandle(snapshot)
    return None


def log_evidence(text: str, map_name: str) -> dict:
    lines = text.splitlines()
    loaded = [line for line in lines if re.search(re.escape(map_name), line, re.I)
              and re.search(r"Bringing\s+.*up for play|LoadMap.*complet|world.*(?:loaded|ready)", line, re.I)]
    network = [line for line in lines if re.search(r"NetDriver|listen(?:ing)?", line, re.I)
               and re.search(r"(?:listen|port|GameNetDriver|IpNetDriver)", line, re.I)
               and not re.search(r"Command line:|game args:|startup.url|launch.command", line, re.I)]
    failures = [line for line in lines if re.search(
        r"Failed to (?:load|find|bind|listen)|Address already in use|Bind failed|Critical error|appError", line, re.I)]
    return {"map_loaded": loaded[-4:], "network": network[-4:], "failures": failures[-4:]}


def read_log(path: Path) -> str:
    try:
        with path.open("rb") as source:
            source.seek(max(0, path.stat().st_size - 4 * 1024 * 1024))
            raw = source.read()
    except OSError:
        return ""
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", "replace")
    if raw[:200].count(b"\0") > 20:
        return raw.decode("utf-16-le", "replace")
    return raw.decode("utf-8", "replace")


def log_format(path: Path) -> str:
    try:
        with path.open("rb") as source:
            raw = source.read(16384)
    except OSError:
        return "missing"
    if not raw:
        return "empty"
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")) or raw[:200].count(b"\0") > 20:
        return "utf16_candidate"
    invalid = sum(b < 32 and b not in (9, 10, 13) or b == 127 for b in raw)
    if invalid / len(raw) > 0.03:
        return "binary_or_encrypted"
    return "text_candidate"


def find_game(root: Path) -> Path:
    for rel in ("Client/Binaries/Win64/TGame.exe", "Binaries/Win64/TGame.exe",
                "Client/Binaries/Win32/TGame.exe", "Binaries/Win32/TGame.exe"):
        candidate = root / rel
        if candidate.is_file():
            return candidate.resolve()
    raise FileNotFoundError(f"No TGame.exe below isolated game root {root}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-mode", action="store_true", required=True)
    parser.add_argument("--seconds", type=float, default=86400)
    parser.add_argument("--command", required=True)
    parser.add_argument("--startup-url", required=True)
    parser.add_argument("--role-port", type=int, required=True)
    parser.add_argument("--ds-port", type=int, required=True)
    parser.add_argument("--native-log", type=Path, required=True)
    parser.add_argument("--ready-file", type=Path, required=True)
    parser.add_argument("--stop-file", type=Path, required=True)
    parser.add_argument("--parent-pid", type=int, default=0)
    parser.add_argument("--game-root", type=Path)
    parser.add_argument("--entry", type=Path, default=os.environ.get("NZ_NATIVE_ENTRY"))
    parser.add_argument("--native-uin", type=int, default=int(os.environ.get("NZ_NATIVE_UIN", "1")))
    parser.add_argument("--startup-timeout", type=float, default=52)
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("This helper currently supports Windows only")
    if not 1 <= args.ds_port <= 65535:
        parser.error("Invalid DS UDP port")
    root_value = args.game_root or os.environ.get("NZ_GAME_ROOT")
    if not root_value:
        parser.error("Set NZ_GAME_ROOT to the isolated instance root")
    sandbox_value = os.environ.get("NZ_NATIVE_SANDBOX_ROOT")
    if not sandbox_value:
        parser.error("Set NZ_NATIVE_SANDBOX_ROOT to an isolated writable instance root")
    sandbox = Path(sandbox_value).resolve()
    exe = find_game(Path(root_value).resolve())
    if not exe.is_relative_to(sandbox):
        parser.error("The native executable must be an actual copy inside the sandbox")
    entry = Path(args.entry).resolve() if args.entry else None
    if entry and (not entry.is_file() or not entry.is_relative_to(sandbox)):
        parser.error("The entry bridge must be an actual copy inside the sandbox")
    for path in (args.native_log, args.ready_file, args.stop_file):
        if not path.resolve().is_relative_to(sandbox):
            parser.error(f"Runtime files must stay in the sandbox: {path}")
    command = windows_arguments(args.command)
    if len(command) < 2 or command[0].lower() != "server":
        parser.error("Expected recovered UE3 server command")
    map_name = args.startup_url.split("?", 1)[0]
    if command[1].split("?", 1)[0] != map_name:
        parser.error("Command and startup-url map mismatch")
    if not re.fullmatch(r"[A-Za-z0-9_/.-]+", map_name):
        parser.error("Invalid map package name")
    if f"?Port={args.ds_port}".lower() not in command[1].lower():
        parser.error("Command port differs from allocated DS port")
    if udp_owners(args.ds_port):
        raise RuntimeError("Allocated DS port already belongs to another process")
    args.ready_file.unlink(missing_ok=True)
    args.native_log.parent.mkdir(parents=True, exist_ok=True)
    args.native_log.unlink(missing_ok=True)
    manifest = args.ready_file.with_suffix(".launch.json")
    launch_command = [str(exe), *command]
    if entry:
        client_root = exe.parent.parent.parent
        launch_command = [str(entry), "-game-root", str(client_root),
                          "-server", "127.0.0.1", "-port", str(args.role_port),
                          "-uin", str(args.native_uin), "-wait=true", "--", *command]
    result = {"state":"starting", "map":map_name, "port":args.ds_port,
              "exe":str(exe), "command":[str(exe), *command],
              "launch_command":launch_command,
              "startup_url":args.startup_url, "helper_pid":os.getpid(),
              "role_port":args.role_port,
              "stop_file":str(args.stop_file.resolve()),
              "ready_file":str(args.ready_file.resolve()),
              "native_log":str(args.native_log.resolve()),
              "mechanism":("existing client-entry TCLS handoff, then UE3 server command; no new injection"
                           if entry else "standard UE3 server command; no injection"),
              "verified_multiplayer":False}
    native = None
    bridged_game = None
    owned_child_observed = False
    started_epoch = time.time()
    started = time.monotonic()
    try:
        stdout_path = args.native_log.with_name(args.native_log.name + ".stdout.log")
        with stdout_path.open("wb") as stdout:
            native = subprocess.Popen(launch_command, cwd=entry.parent if entry else exe.parent,
                                      stdout=stdout, stderr=subprocess.STDOUT,
                                      creationflags=subprocess.CREATE_NO_WINDOW)
            result["launcher_pid"] = native.pid
            if not entry:
                result["pid"] = native.pid
            atomic_json(manifest, result)
            ready = False
            while time.monotonic() - started < args.seconds:
                if entry and bridged_game is None:
                    bridged_game = game_child(native.pid, exe, entry_log=stdout_path,
                                              started_epoch=started_epoch)
                    if bridged_game:
                        owned_child_observed = True
                        result["pid"] = bridged_game.pid
                        result["game_identity_method"] = bridged_game.identity_method
                        result["game_path_visible"] = bridged_game.path_visible
                        result["game_created_epoch"] = bridged_game.created_epoch
                        atomic_json(manifest, result)
                if native.poll() is not None:
                    result.update(state="exited", exit_code=native.returncode)
                    break
                if args.stop_file.exists() or not process_alive(args.parent_pid):
                    result["state"] = "stopped"
                    break
                evidence = log_evidence(read_log(args.native_log), map_name)
                engine_pid = bridged_game.pid if bridged_game else (None if entry else native.pid)
                owns_port = engine_pid is not None and engine_pid in udp_owners(args.ds_port)
                engine_alive = bridged_game.alive() if bridged_game else not entry
                if not ready and engine_alive and owns_port and evidence["map_loaded"] and evidence["network"] and not evidence["failures"]:
                    result.update(state="native_world_ready", evidence=evidence,
                                  udp_owner_verified=True,
                                  note="Native world readiness; two-client PVE still requires separate validation")
                    atomic_json(args.ready_file, result)
                    atomic_json(manifest, result)
                    print(json.dumps(result, ensure_ascii=False), flush=True)
                    ready = True
                if not ready and time.monotonic() - started > args.startup_timeout:
                    result.update(state="not_ready", evidence=evidence,
                                  udp_owners=sorted(udp_owners(args.ds_port)))
                    break
                time.sleep(0.25)
            else:
                result["state"] = "expired"
    except BaseException as exc:
        result.update(state="failed", error=f"{type(exc).__name__}: {exc}")
    finally:
        if entry and bridged_game is None and native is not None:
            try:
                bridged_game = game_child(native.pid, exe, entry_log=stdout_path,
                                          started_epoch=started_epoch)
                if bridged_game:
                    owned_child_observed = True
                    result["pid"] = bridged_game.pid
                    result["game_identity_method"] = bridged_game.identity_method
                    result["game_path_visible"] = bridged_game.path_visible
            except BaseException as exc:
                result["cleanup_identity_error"] = str(exc)
        if bridged_game is not None:
            try:
                bridged_game.terminate()
                result["game_exit_observed"] = not bridged_game.alive()
            except OSError as exc:
                result["cleanup_error"] = str(exc)
            finally:
                bridged_game.close()
        if native is not None and native.poll() is None:
            native.terminate()
            try:
                native.wait(timeout=5)
            except subprocess.TimeoutExpired:
                native.kill()
                native.wait(timeout=5)
        args.ready_file.unlink(missing_ok=True)
        if entry and not owned_child_observed:
            result["owned_game_cleanup_status"] = "unobserved; not a zero-residual claim"
        result["log_format"] = log_format(args.native_log)
        if result["log_format"] == "binary_or_encrypted":
            result["observation_limit"] = (
                "Native log may be encrypted. Absence of plaintext map/listen lines is not "
                "proof that the engine or its network world failed; readiness remains unverified. "
                "A log decoder or verified real-client UE3 welcome/world observation is required.")
        result["elapsed_seconds"] = round(time.monotonic() - started, 3)
        atomic_json(manifest, result)
        print(json.dumps(result, ensure_ascii=False), flush=True)
    return 0 if result["state"] in ("stopped", "expired") else 1


if __name__ == "__main__":
    raise SystemExit(main())
