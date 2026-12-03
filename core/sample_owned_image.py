"""Read only executable image sections of one attested, isolated game process.

No process writes, protection changes, injection, drivers, heap dumps or broad
process scans. Raw section files must remain outside the source repository.
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import struct

from probe_engine_command import atomic_json, entry_attests

PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_VM_READ = 0x0010
MAX_PE_HEADER = 65536
PROJECT_SANDBOX = Path(__file__).resolve().parents[1] / "sandbox"


class ProcessBasicInformation(ctypes.Structure):
    _fields_ = [("ExitStatus", wintypes.LONG), ("PebBaseAddress", ctypes.c_void_p),
                ("AffinityMask", ctypes.c_size_t), ("BasePriority", wintypes.LONG),
                ("UniqueProcessId", ctypes.c_size_t),
                ("InheritedFromUniqueProcessId", ctypes.c_size_t)]


class ReadOnlyProcess:
    def __init__(self, pid):
        self.pid = pid
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.kernel.OpenProcess.restype = wintypes.HANDLE
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.kernel.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p,
                                                  ctypes.c_void_p, ctypes.c_size_t,
                                                  ctypes.POINTER(ctypes.c_size_t)]
        self.kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD,
                                                          wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        self.kernel.GetProcessTimes.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.FILETIME),
                                               ctypes.POINTER(wintypes.FILETIME),
                                               ctypes.POINTER(wintypes.FILETIME), ctypes.POINTER(wintypes.FILETIME)]
        self.kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        self.handle = self.kernel.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self):
        if self.handle:
            self.kernel.CloseHandle(self.handle)
            self.handle = None

    def alive(self):
        code = wintypes.DWORD()
        if not self.kernel.GetExitCodeProcess(self.handle, ctypes.byref(code)):
            raise ctypes.WinError(ctypes.get_last_error())
        return code.value == 259

    def read(self, address, length):
        buf = ctypes.create_string_buffer(length)
        read = ctypes.c_size_t()
        ok = self.kernel.ReadProcessMemory(self.handle, address, buf, length, ctypes.byref(read))
        if not ok or read.value != length:
            error = ctypes.get_last_error()
            raise OSError(error, f"ReadProcessMemory failed at 0x{address:x}: requested {length}, read {read.value}")
        return buf.raw

    def basic(self):
        ntdll = ctypes.WinDLL("ntdll", use_last_error=True)
        ntdll.NtQueryInformationProcess.argtypes = [wintypes.HANDLE, wintypes.ULONG, ctypes.c_void_p,
                                                   wintypes.ULONG, ctypes.POINTER(wintypes.ULONG)]
        ntdll.NtQueryInformationProcess.restype = wintypes.LONG
        result = ProcessBasicInformation()
        returned = wintypes.ULONG()
        status = ntdll.NtQueryInformationProcess(self.handle, 0, ctypes.byref(result),
                                                ctypes.sizeof(result), ctypes.byref(returned))
        if status < 0:
            raise OSError(status, f"NtQueryInformationProcess failed NTSTATUS=0x{status & 0xffffffff:08x}")
        return result

    def creation_time(self):
        created, exited, kernel, user = [wintypes.FILETIME() for _ in range(4)]
        if not self.kernel.GetProcessTimes(self.handle, ctypes.byref(created), ctypes.byref(exited),
                                           ctypes.byref(kernel), ctypes.byref(user)):
            raise ctypes.WinError(ctypes.get_last_error())
        return ((created.dwHighDateTime << 32) | created.dwLowDateTime) / 10000000 - 11644473600

    def path(self):
        value = ctypes.create_unicode_buffer(32768)
        size = wintypes.DWORD(len(value))
        if not self.kernel.QueryFullProcessImageNameW(self.handle, 0, value, ctypes.byref(size)):
            return None, ctypes.get_last_error()
        return Path(value.value), None

    def image_base(self, basic):
        # PEB.ImageBaseAddress in a 64-bit process: one known 8-byte field only.
        return struct.unpack("<Q", self.read(basic.PebBaseAddress + 0x10, 8))[0]


def pe_header_length(data):
    """Bound the PE section table before allocating or reading remote bytes."""
    if len(data) < 64 or data[:2] != b"MZ":
        raise ValueError("PE DOS signature is unavailable or changed")
    nt = struct.unpack_from("<I", data, 0x3c)[0]
    if nt < 64 or nt + 24 > MAX_PE_HEADER:
        raise ValueError("PE NT header offset is outside the bounded header")
    if len(data) < nt + 24:
        return nt + 24
    if data[nt:nt+4] != b"PE\0\0":
        raise ValueError("PE NT signature is unavailable or changed")
    count = struct.unpack_from("<H", data, nt + 6)[0]
    optional_size = struct.unpack_from("<H", data, nt + 20)[0]
    if not 1 <= count <= 96 or not 112 <= optional_size <= 4096:
        raise ValueError("PE section count or optional header size is invalid")
    end = nt + 24 + optional_size + count * 40
    if end > MAX_PE_HEADER:
        raise ValueError("PE section table exceeds the bounded header")
    return end


def remote_pe_headers(process, base):
    data = process.read(base, 64)
    while (end := pe_header_length(data)) > len(data):
        data = process.read(base, end)
    return data


def parse_pe(data):
    end = pe_header_length(data)
    if len(data) < end:
        raise ValueError("PE header or section table is truncated")
    nt = struct.unpack_from("<I", data, 0x3c)[0]
    machine, count, timestamp = struct.unpack_from("<HHI", data, nt + 4)
    optional_size = struct.unpack_from("<H", data, nt + 20)[0]
    optional = nt + 24
    if machine != 0x8664 or struct.unpack_from("<H", data, optional)[0] != 0x20b:
        raise ValueError("Expected x64 PE32+ image")
    image_size = struct.unpack_from("<I", data, optional + 56)[0]
    if not end <= image_size <= 512 * 1024 * 1024:
        raise ValueError("PE image size is outside the bounded image")
    sections = []
    for i in range(count):
        off = optional + optional_size + i * 40
        name = data[off:off+8].rstrip(b"\0").decode("ascii", "replace")
        virtual_size, rva, raw_size, raw_offset = struct.unpack_from("<IIII", data, off + 8)
        characteristics = struct.unpack_from("<I", data, off + 36)[0]
        if not 0 < rva < image_size or rva + virtual_size > image_size:
            raise ValueError("PE section range is outside its image")
        sections.append({"index":i,"name":name,"rva":rva,"virtual_size":virtual_size,
                         "raw_size":raw_size,"raw_offset":raw_offset,"characteristics":characteristics})
    return {"machine":machine,"timestamp":timestamp,"image_size":image_size,"sections":sections}


def sample(args):
    sandbox = args.sandbox_root.resolve()
    exe = args.expected_exe.resolve()
    output = args.output_root.resolve()
    log = args.entry_log.resolve()
    if not sandbox.is_relative_to(PROJECT_SANDBOX.resolve()):
        raise ValueError("The isolated root must be inside this project's private sandbox")
    if not exe.is_relative_to(sandbox) or not log.is_relative_to(sandbox) or not output.is_relative_to(sandbox):
        raise ValueError("Executable, attestation and private output must all stay inside the isolated sandbox")
    if exe.name.casefold() != "tgame.exe" or not exe.is_file():
        raise ValueError("Only the copied TGame.exe is a supported production target")
    if output.exists():
        raise FileExistsError("Use a fresh private output directory for each sample")
    if not entry_attests(log, exe, args.pid):
        raise ValueError("Current entry log does not attest the expected executable and exact PID/TCLS mapping")
    expected_created = datetime.fromisoformat(args.created_utc.replace("Z", "+00:00")).timestamp()
    original = exe.read_bytes()
    expected = parse_pe(original[:MAX_PE_HEADER])
    output.mkdir(parents=True)
    result = {"project":"COOP26", "level":"read-only executable image sampling; no network-world claim",
              "pid":args.pid,"parent_pid":args.parent_pid,"expected_executable":str(exe),
              "expected_executable_sha256":hashlib.sha256(original).hexdigest(),
              "entry_log":str(log),"requested_access":"PROCESS_QUERY_INFORMATION | PROCESS_VM_READ (0x410)",
              "output_private":True,"heap_read":False,"process_writes":False,"sections":[],
              "passed":False}
    process = None
    try:
        process = ReadOnlyProcess(args.pid)
        if not process.alive():
            raise ValueError("Attested process already exited; no remote image was read")
        basic = process.basic()
        if basic.UniqueProcessId != args.pid or basic.InheritedFromUniqueProcessId != args.parent_pid:
            raise ValueError("Held process PID/parent identity differs from the attested entry child")
        created = process.creation_time()
        if abs(created - expected_created) >= .001:
            raise ValueError("Held process creation time differs from the recorded child")
        observed_path, path_error = process.path()
        if observed_path and observed_path.resolve() != exe:
            raise ValueError("Held process executable path differs from the isolated copy")
        result.update(created_epoch=created,image_path_visible=observed_path is not None,
                      path_query_error=path_error,identity_verified=True)
        base = process.image_base(basic)
        loaded = parse_pe(remote_pe_headers(process, base))
        if any(loaded[k] != expected[k] for k in ("machine","timestamp","image_size","sections")):
            raise ValueError("Loaded PE headers do not match the expected copied executable")
        result["image_base"] = hex(base)
        for section in loaded["sections"]:
            if not section["characteristics"] & 0x20000000:
                continue
            size = section["virtual_size"] or section["raw_size"]
            if size > 128 * 1024 * 1024 or section["rva"] + size > loaded["image_size"]:
                raise ValueError("Executable section size is outside the verified image")
            record = dict(section, requested_bytes=size, readable_bytes=0, errors=[])
            data = bytearray(size)
            for offset in range(0,size,65536):
                count = min(65536,size-offset)
                try:
                    data[offset:offset+count] = process.read(base + section["rva"] + offset,count)
                    record["readable_bytes"] += count
                except OSError as exc:
                    record["errors"].append({"rva":section["rva"]+offset,"bytes":count,
                                               "win32_error":exc.errno,"message":str(exc)})
                    if exc.errno == 5:
                        raise  # No privilege/protection workaround on access denial.
            name = f"execute-{section['index']:02d}-{section['rva']:08x}.bin"
            (output/name).write_bytes(data)
            original_section = original[section["raw_offset"]:section["raw_offset"]+size]
            record.update(file=name,sha256=hashlib.sha256(data).hexdigest(),
                          source_section_sha256=hashlib.sha256(original_section).hexdigest(),
                          complete=record["readable_bytes"] == size)
            result["sections"].append(record)
        result["process_alive_at_completion"] = process.alive()
        result["passed"] = (result["process_alive_at_completion"] and bool(result["sections"])
                            and all(s["complete"] for s in result["sections"]))
    except BaseException as exc:
        result.update(error_type=type(exc).__name__,error=str(exc),
                      win32_error=getattr(exc,"winerror",None) or getattr(exc,"errno",None))
    finally:
        if process:
            process.close()
        atomic_json(output/"sample-report.json",result)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pid",type=int,required=True)
    p.add_argument("--parent-pid",type=int,required=True)
    p.add_argument("--created-utc",required=True)
    p.add_argument("--expected-exe",type=Path,required=True)
    p.add_argument("--entry-log",type=Path,required=True)
    p.add_argument("--output-root",type=Path,required=True)
    p.add_argument("--sandbox-root",type=Path,required=True)
    args=p.parse_args()
    result=sample(args)
    print(json.dumps({k:v for k,v in result.items() if k!="sections"},ensure_ascii=False))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
