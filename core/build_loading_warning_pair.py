"""Expose existing loading and restart log messages in paired private packages."""
import argparse
import json
from pathlib import Path
import struct

import build_listen_candidate as common
from build_preload_gate_diagnostics import IteratorDecoder
from inspect_local_travel import PackageView

LISTEN_SHA = "4c16770369c0712a731f8cbae86089ab72a735326abb498022e3f69129ea3dfe"
SITES = {
    "TGGame.PostLogin": {"TGGame::PostLogin(), GameSettings.Flags="},
    "TGPlayerController.NotifyClientLoadingProcessComplete": {
        ": Client tell Server that it is loading complete.",
        ": is in spectator mode, cannot spawn pawn.",
    },
    "TGGame.RestartPlayer": {
        ": Server want to RestartPlayer, but Client is not loading complete.",
        ": is in spectator mode, cannot spawn pawn.",
        "RestartPlayer Error 1: TGPRI = ",
    },
}


def script_variants(package, qualified):
    if not qualified.endswith(".NotifyClientLoadingProcessComplete"):
        for variant in package.function_variants(qualified):
            yield variant["script_offset"], variant["script_storage_size"], variant["script_memory_size"]
        return
    # This RPC has a 17-byte trailer. The checked non-RPC parser expects 15.
    for table in (0x35919c, 0x6428fb6):
        size, offset = struct.unpack_from("<ii", package.data, table + 32)
        memory, storage = struct.unpack_from("<II", package.data, offset + 40)
        if (offset + 48, storage, memory, size - 48 - storage) != (0xf29ad3, 470, 626, 17):
            raise ValueError("Notify export coordinates differ")
        yield offset + 48, storage, memory


def build(package, base):
    if common.sha(package.data) != common.SOURCE_SHA256:
        raise ValueError("Unexpected original package")
    base_sha = common.sha(base)
    if base_sha not in (common.SOURCE_SHA256, LISTEN_SHA):
        raise ValueError("Unexpected diagnostic base")
    output = bytearray(base)
    changed = set()
    sites = []
    for qualified, markers in SITES.items():
        for start, size, memory in dict.fromkeys(script_variants(package, qualified)):
            script = base[start:start + size]
            decoder = IteratorDecoder(script, package)
            roots = decoder.decode(memory)
            found = set()
            converted = set()
            for root in roots:
                if root.get("native") not in (231, 232):
                    continue
                text = {node["value"] for node in common.walk(root) if node["opcode"] == 31}
                matches = text & markers
                if not matches:
                    continue
                if len(matches) != 1 or found & matches:
                    raise ValueError(f"Ambiguous log marker in {qualified}")
                found.update(matches)
                args = root["children"]
                if root["native"] == 231:
                    if len(args) != 3:
                        raise ValueError("Log argument count differs")
                    positions = [root["storage"], args[1]["storage"], args[2]["storage"]]
                    if [script[pos] for pos in positions] != [231, 0x4a, 0x16]:
                        raise ValueError("Log argument shape differs")
                    for position, value in zip(positions, (232, 0x16, 0x0b)):
                        output[start + position] = value
                        changed.add(start + position)
                    converted.add(root["memory"])
                elif len(args) != 2 or args[-1]["opcode"] != 0x16:
                    raise ValueError("Warn argument shape differs")
                sites.append({"function": qualified, "script_offset": start,
                              "vm": root["memory"], "marker": matches.pop(),
                              "converted": root["memory"] in converted})
            if found != markers:
                raise ValueError(f"Missing selected logs in {qualified}")
            decoded = IteratorDecoder(output[start:start + size], package).decode(memory)
            by_memory = {root["memory"]: root for root in decoded}
            for root in roots:
                current = by_memory[root["memory"]]
                if root["memory"] not in converted:
                    if current != root:
                        raise ValueError("An unrelated expression changed")
                elif (current["native"] != 232 or current["children"][0] != root["children"][0]
                      or by_memory[root["end_memory"] - 1]["opcode"] != 0x0b):
                    raise ValueError("Converted log message or coordinates changed")
    differences = {i for i, (old, new) in enumerate(zip(base, output)) if old != new}
    if differences != changed or len(base) != len(output):
        raise ValueError("Output differs outside selected log operands")
    return bytes(output), {
        "schema": "Existing stock loading/restart message text via WarnInternal",
        "base_sha256": base_sha,
        "candidate_sha256": common.sha(output),
        "changed_bytes": len(changed),
        "sites": sites,
        "positive_control": "Same-run PostLogin warning, then a loading-specific positive observation in playable original Map540",
        "limits": "Warn delivery is unverified. Controller labels are not authenticated identity. Notify entry does not report timer state, actual restart dispatch or Pawn. The restart error marker identifies only its own branch."
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("base", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    directory = args.output_dir.resolve()
    if not directory.is_relative_to(common.PROJECT_SANDBOX.resolve()) or directory.exists():
        raise ValueError("Use a fresh directory inside the private sandbox")
    artifact, manifest = build(PackageView(args.original), args.base.read_bytes())
    directory.mkdir()
    path = directory / "UTGame.loading-warnings.u"
    path.write_bytes(artifact)
    if common.sha(path.read_bytes()) != manifest["candidate_sha256"]:
        raise ValueError("Artifact readback differs")
    (directory / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: manifest[key] for key in ("base_sha256", "candidate_sha256", "changed_bytes")}))
