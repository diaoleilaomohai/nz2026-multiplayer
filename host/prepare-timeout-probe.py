"""Prepare/apply/restore one workspace-only initial-connect timing diagnostic.

Only [IpDrv.TcpNetDriver] InitialConnectTimeout changes180to15. This diagnoses
timing causality; faster failure is never a networking or PVE fix.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
INSTANCE = ROOT / "sandbox/host-pve-01"
TARGET = INSTANCE / "Client/Engine/Config/BaseEngine.ini"
SOURCE = Path(r"E:\夸克\NZ2026\本体\NZ26\Client\Engine\Config\BaseEngine.ini")
DIRECTORY = ROOT / "sandbox/timeout-probe-v1"
sys.path.insert(0, str(ROOT / "core/deps"))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def codec():
    path = SOURCE.parents[3] / "rate_tool/rate_switch.py"
    spec = importlib.util.spec_from_file_location("coop26_timeout_readonly_codec", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def physical_target():
    cursor = TARGET
    while cursor != ROOT.parent:
        if cursor.is_symlink() or cursor.is_junction():
            raise ValueError("Workspace target ancestry must be physical: " + str(cursor))
        cursor = cursor.parent
    if not TARGET.resolve().is_relative_to(INSTANCE.resolve()) or os.path.samefile(TARGET, SOURCE):
        raise ValueError("Target is not an independent workspace config")


def prepare():
    physical_target()
    if DIRECTORY.exists():
        raise ValueError("Use the existing immutable prepared artifact; do not overwrite history")
    data = TARGET.read_bytes()
    source = SOURCE.read_bytes()
    if data != source:
        raise ValueError("Expected copied BaseEngine bytes equal the original before this single-variable probe")
    module = codec()
    plain = module.decrypt_container(data)
    encoding = "utf-16" if plain.startswith((b"\xff\xfe", b"\xfe\xff")) else "latin1"
    text = plain.decode(encoding)
    lines = text.splitlines(keepends=True)
    section = ""
    selected = []
    for number, line in enumerate(lines):
        if line.strip().startswith("["):
            section = line.strip()
        if section == "[IpDrv.TcpNetDriver]" and line.rstrip("\r\n") == "InitialConnectTimeout=180.0":
            selected.append(number)
    if len(selected) != 1:
        raise ValueError("Expected exactly one precise IP driver timeout180 line")
    position = selected[0]
    lines[position] = lines[position].replace("=180.0", "=15.0", 1)
    modified_text = "".join(lines)
    modified = modified_text.encode(encoding)
    assert text.encode(encoding) == plain
    assert len(modified) == len(plain) - (2 if encoding == "utf-16" else 1)
    assert modified_text.splitlines()[position] == "InitialConnectTimeout=15.0"
    before_lines, after_lines = text.splitlines(keepends=True), modified_text.splitlines(keepends=True)
    assert [i for i,(old,new) in enumerate(zip(before_lines,after_lines)) if old != new] == [position]
    assert text.count("InitialConnectTimeout=30.0") == modified_text.count("InitialConnectTimeout=30.0")
    candidate = module.encrypt_container(modified, magic=data[:4]) if data[:4] in (module.MAGIC,module.MAGIC_OLD) else modified
    assert module.decrypt_container(candidate) == modified
    DIRECTORY.mkdir()
    (DIRECTORY / "BaseEngine.original.ini").write_bytes(data)
    (DIRECTORY / "BaseEngine.timeout15.ini").write_bytes(candidate)
    manifest = dict(project="COOP26", at_utc=datetime.now(timezone.utc).isoformat(),
                    level="Single-variable workspace timeout causal probe; no functional fix",
                    target=str(TARGET), source_sha256=sha(source), original_sha256=sha(data),
                    candidate_sha256=sha(candidate), original_plain_sha256=sha(plain), candidate_plain_sha256=sha(modified),
                    section="[IpDrv.TcpNetDriver]", property="InitialConnectTimeout", old=180.0, new=15.0,
                    changed_line_1based=position+1, changed_plaintext_lines=1, demo_recording_timeout_unchanged=True,
                    encrypted_roundtrip_verified=True, original_install_unchanged=sha(SOURCE.read_bytes())==sha(source),
                    package_unchanged_sha256=sha((ROOT / "sandbox/asset-overlay-listen-v1/UTGame.u").read_bytes()),
                    limitations=["In-process effective config value is not observed directly.",
                                 "Only timing shift of existing stage232/233/stat423d/listener release can support causality; faster failure is not PVE success."])
    (DIRECTORY / "manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(manifest,ensure_ascii=False,indent=2))


def deploy(action):
    physical_target()
    manifest = json.loads((DIRECTORY / "manifest.json").read_text(encoding="utf8"))
    expected = manifest["original_sha256"] if action == "apply" else manifest["candidate_sha256"]
    replacement = DIRECTORY / ("BaseEngine.timeout15.ini" if action == "apply" else "BaseEngine.original.ini")
    replacement_hash = manifest["candidate_sha256"] if action == "apply" else manifest["original_sha256"]
    if sha(TARGET.read_bytes()) != expected or sha(replacement.read_bytes()) != replacement_hash:
        raise ValueError("Current target/artifact differs from exact expected reversible state")
    source_before = sha(SOURCE.read_bytes())
    TARGET.write_bytes(replacement.read_bytes())
    if sha(TARGET.read_bytes()) != replacement_hash or sha(SOURCE.read_bytes()) != source_before:
        raise ValueError("Readback/source integrity verification failed")
    result = dict(project="COOP26", at_utc=datetime.now(timezone.utc).isoformat(), action=action,
                  target_sha256=replacement_hash, source_sha256=source_before, source_unchanged=True,
                  single_variable="IpDrv.TcpNetDriver InitialConnectTimeout180to15", runtime_verified=False)
    (ROOT / "reports" / ("timeout-probe-" + action + ".json")).write_text(json.dumps(result,indent=2),encoding="utf8")
    print(json.dumps(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "apply", "restore"))
    parser.add_argument("--stopped-confirmed", action="store_true", required=True)
    args = parser.parse_args()
    prepare() if args.action == "prepare" else deploy(args.action)
