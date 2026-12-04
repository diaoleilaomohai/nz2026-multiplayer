"""Build paired Notify-entry telemetry from clean original and Listen bases."""
import argparse
import json
from pathlib import Path
import struct

import build_listen_candidate as listen
import build_local_host_candidate as host
import build_object_state_diagnostics as objects
import build_zone_diagnostics as zone
from inspect_local_travel import PackageView
from ue3_script import Decoder

NOTIFY_OFFSET = 0xf29ad3
NOTIFY_SIZE = 470
NOTIFY_VM = 626
STAGE_KEY = -238
VALUE_SIGNATURE = 0x234A0


def decode_value(key, player_id, value):
    if key == STAGE_KEY and player_id > 0 and VALUE_SIGNATURE <= value <= VALUE_SIGNATURE + 7:
        return value - VALUE_SIGNATURE
    return None


def clean_listen(package):
    data, _ = listen.build(package)
    output = bytearray(data)
    for name, kind in ((host.PBP, "pbp"), (host.LOADER, "loader")):
        seen = set()
        for body in package.function_variants(name):
            start = body["script_offset"]
            if start in seen:
                continue
            seen.add(start)
            end = start + body["script_storage_size"]
            output[start:end], _ = host.mutate(body, package, bytes(output[start:end]), kind)
    return bytes(output)


def payload(package, notify, roots, helper):
    notify_guard = roots[2]
    timer = next(node for node in listen.walk(notify_guard)
                 if node.get("function", {}).get("name") == "IsTimerActive")
    if notify_guard["memory"] != 91:
        raise ValueError("Notify timer guard changed")
    spectator = roots[5]["children"][0]
    if roots[5]["memory"] != 138:
        raise ValueError("Notify spectator guard changed")
    timer_value = b"\x38\x41" + zone.node_bytes(notify, timer)
    spectator_value = b"\x38\x41" + zone.node_bytes(notify, spectator)
    pawn_value = objects.nonnull(objects.inst(-3262))
    mask = b"\x9e\x9e" + timer_value
    mask += b"\x94" + spectator_value + b"\x24\x01\x16\x16"
    mask += b"\x94" + pawn_value + b"\x24\x02\x16\x16"
    mask = b"\x9e" + zone.integer(VALUE_SIGNATURE) + mask + b"\x16"

    pri = b"\x2e" + zone.ref(39812) + objects.inst(-3265)
    player_id = objects.context(pri, objects.inst(-3097), -3097, package)
    typed_guard = b"\x77" + pri + b"\x2a\x16"
    positive_id = b"\x97" + player_id + b"\x25\x16"

    init = package.function_variants("TGGame.InitGame")[-1]
    script = init["script"]
    roots = Decoder(script, package).decode(init["script_memory_size"])
    outer = next(node for node in roots if node["memory"] == 1369)
    native = outer["children"][1]
    if native["function"]["name"] != "TGOnlineClient.OnlinRequest_NtfRoleFigureActionReport":
        raise ValueError("Native report template changed")
    args = player_id + zone.integer(STAGE_KEY) + mask + b"\x16"
    prefix = bytearray(script[outer["storage"]:native["storage"]])
    struct.pack_into("<H", prefix, outer["children"][0]["end_storage"] - outer["storage"],
                     9 + objects.measured(args, package))
    report = bytes(prefix) + script[native["storage"]:native["children"][0]["storage"]] + args
    guards = b"\x07\x00\x00" + typed_guard + b"\x07\x00\x00" + positive_id
    target = objects.measured(guards + report, package)
    code = bytearray(guards + report + b"\x04\x0b")
    struct.pack_into("<H", code, 1, target)
    struct.pack_into("<H", code, 4 + len(typed_guard), target)
    interior = dict(helper, script_storage_size=helper["script_storage_size"] - 1,
                    script_memory_size=helper["script_memory_size"] - 1)
    body, padding = zone.balanced(bytes(code), interior, package)
    return body + b"\x53", padding


def build(package):
    if listen.sha(package.data) != listen.SOURCE_SHA256:
        raise ValueError("Original hash differs")
    for row in (0x35919c, 0x6428fb6):
        size, start = struct.unpack_from("<ii", package.data, row + 32)
        memory, storage = struct.unpack_from("<II", package.data, start + 40)
        if (size, start + 48, memory, storage) != (535, NOTIFY_OFFSET, NOTIFY_VM, NOTIFY_SIZE):
            raise ValueError("Notify RPC coordinates differ")
    notify = package.data[NOTIFY_OFFSET:NOTIFY_OFFSET + NOTIFY_SIZE]
    roots = Decoder(notify, package).decode(NOTIFY_VM)
    first = roots[0]
    if first["native"] != 231 or first["end_storage"] != 79 or first["end_memory"] != 79:
        raise ValueError("Notify entry envelope differs")
    call = zone.virtual("ShowMoveStats", package)
    patched = call.ljust(79, b"\x0b") + notify[79:]
    after = Decoder(patched, package).decode(NOTIFY_VM)
    if [node for node in after if node["memory"] >= 79] != roots[1:]:
        raise ValueError("Notify flow after entry was changed")

    helper = package.function(zone.LOCAL_HELPER)
    start = helper["script_offset"]
    end = start + helper["script_storage_size"]
    if {variant["script_offset"] for variant in package.function_variants(zone.LOCAL_HELPER)} != {start}:
        raise ValueError("Multiple physical Show helper bodies")
    body, padding = payload(package, notify, roots, helper)
    Decoder(body, package).decode(helper["script_memory_size"])
    results = {}
    for name, base in (("original", package.data), ("listen", clean_listen(package))):
        if base[start:end] != helper["script"] or base[NOTIFY_OFFSET:NOTIFY_OFFSET + NOTIFY_SIZE] != notify:
            raise ValueError("Unexpected helper or Notify bytes in clean base")
        needles = (call[:-1], b"\x1c" + zone.ref(helper["index"]))
        if any(needle in base[package.inferred_export_end:] for needle in needles):
            raise ValueError("A preexisting Show helper caller was found")
        output = bytearray(base)
        output[start:end] = body
        output[NOTIFY_OFFSET:NOTIFY_OFFSET + NOTIFY_SIZE] = patched
        results[name] = (bytes(output), {
            "base_sha256": listen.sha(base),
            "candidate_sha256": listen.sha(output),
            "schema": {"key": STAGE_KEY, "item": "positive PlayerID on typed TGPRI",
                       "accepted_value_min": VALUE_SIGNATURE,
                       "accepted_value_max": VALUE_SIGNATURE + 7,
                       "bit0": "original wait timer active at Notify entry",
                       "bit1": "original spectator predicate at Notify entry",
                       "bit2": "Pawn non-null at Notify entry"},
            "helper_padding": padding,
            "scope": "Single owner, original positive delivery control required. No dispatch or post-Restart sample."
        })
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    target = args.output.resolve()
    if not target.is_relative_to(listen.PROJECT_SANDBOX.resolve()) or target.exists():
        raise ValueError("Use a new private sandbox directory")
    results = build(PackageView(args.original))
    target.mkdir()
    for name, (artifact, manifest) in results.items():
        directory = target / name
        directory.mkdir()
        path = directory / "UTGame.notify-entry.u"
        path.write_bytes(artifact)
        if listen.sha(path.read_bytes()) != manifest["candidate_sha256"]:
            raise ValueError("Artifact readback differs")
        (directory / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf8")
        print(name, manifest["base_sha256"], manifest["candidate_sha256"])
