"""Review fixed one-owner UI artifact against the independently reviewed probes.

No builder import, game launch, package write or gameplay claim.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core"))
from inspect_local_travel import PackageView
from ue3_script import Decoder


def semantic(node):
    return {key: ([semantic(x) for x in value] if key == "children" else value)
            for key, value in node.items() if key not in ("storage", "memory", "end_storage", "end_memory")}


def evaluate(node, mode):
    children = [n for n in node.get("children", []) if n["opcode"] != 0x16]
    if node["opcode"] == 0x24:
        return node["value"]
    if node["opcode"] == 0x01 and node["object"]["name"] == "NetMode":
        return mode
    if node["opcode"] == 0x19:
        return evaluate(children[-1], mode)
    if node["opcode"] == 0x38 and node["cast"] == 0x3a:
        return int(evaluate(children[0], mode))
    if node.get("native") == 158:
        return evaluate(children[0], mode) | evaluate(children[1], mode)
    if node.get("native") == 154:
        return evaluate(children[0], mode) == evaluate(children[1], mode)
    raise ValueError(node)


def main():
    base = PackageView(ROOT / "sandbox/zone-probes-v3/UTGame.zone-probes.u")
    candidate = PackageView(ROOT / "sandbox/host-ui-candidate-v1/UTGame.host-ui.u")
    sha = lambda data: hashlib.sha256(data).hexdigest()
    assert sha(base.data) == "f3fd30688770467f2d2cf9ea3279bb8e229e84700ba988b527594fac75c31a8c"
    assert sha(candidate.data) == "0baba026a48c8af157dd02ad2978dc2012fe8f82597bba79bec2439b0a64627c"
    expected = bytearray(base.data)
    evidence = []
    cases = 0
    for old in base.function_variants("TGPlayerController.PostBeginPlay"):
        new = next(f for f in candidate.function_variants(old["qualified"])
                   if f["script_offset"] == old["script_offset"])
        old_decoder = Decoder(old["script"], base)
        old_roots = old_decoder.decode(old["script_memory_size"])
        new_decoder = Decoder(new["script"], candidate)
        new_roots = new_decoder.decode(new["script_memory_size"])
        guard = next(n for n in old_roots if n["memory"] == 288)
        new_guard = next(n for n in new_roots if n["memory"] == 288)
        old_or = guard["children"][0]["children"][0]
        operand = old_or["children"][1]
        assert old_or["native"] == 158 and operand["cast"] == 65
        assert operand["children"][0]["function"]["name"] == "IsLocalPlayerController"
        assert operand["end_storage"] - operand["storage"] == 12
        assert operand["end_memory"] - operand["memory"] == 12
        lo, hi, stop = operand["storage"], operand["end_storage"], guard["end_storage"]
        patched = old["script"][:lo] + b"\x24\x01" + old["script"][hi:stop] + b"\x0b" * 10 + old["script"][stop:]
        assert patched == new["script"]
        start = old["script_offset"]
        expected[start:start + len(patched)] = patched
        assert new_guard["end_memory"] == 333 and new_guard["target"] == guard["target"] == 542
        assert all(n["opcode"] == 11 for n in new_roots if 333 <= n["memory"] < 343)
        assert [n["target"] for n in old_roots if "target" in n] == [n["target"] for n in new_roots if "target" in n]
        for old_root in old_roots:
            if old_root["memory"] == 288:
                continue
            new_root = next(n for n in new_roots if n["memory"] == old_root["memory"])
            assert old_root == new_root
        assert next(n for n in new_roots if n["memory"] == 278)["function"]["name"] == "ShowMoveStats"
        ui_call = next(n for n in new_decoder.nodes if n["memory"] == 364)
        assert ui_call["function"]["name"] == "StartMatch"
        for mode in range(256):
            for local in (False, True):
                actual = evaluate(new_guard["children"][0], mode)
                assert actual == (mode in (2, 3))
                old_value = (mode | int(local)) == 3
                if mode != 2:
                    assert actual == old_value
                cases += 1
        evidence.append(dict(function=old["qualified"], script_offset=start,
                             exact_guard_replacement=True, guard_vm=[288,333], nop_vm=[333,343],
                             original_false_target=542, original_ui_call_vm=364,
                             original_all_other_nodes_and_targets_equal=True, actual_local_probe_vm=[278,288]))
    assert bytes(expected) == candidate.data and len(evidence) == 2
    report = dict(project="COOP26", at_utc=datetime.now(timezone.utc).isoformat(), passed=True,
                  level="Independent exact one-owner UI candidate review; runtime pending", candidate_sha256=sha(candidate.data),
                  base_probe_v3_sha256=sha(base.data), bytes=len(candidate.data),
                  changed_bytes=sum(a != b for a,b in zip(base.data,candidate.data)), cases=cases,
                  functions=evidence, loader_character_all_diagnostics_and_other_bytes_identical=True,
                  no_header_table_function_length_or_vm_size_changes=True,
                  inheritance="All other bytecode, including authenticated no-store probes, valid Context skips, immediate void Returns and unreachable padding, is byte-identical to independently reviewed probe-v3.",
                  ui_identity="PBP assigns UIClient from static UIRoot.GetSceneClient, a shared process UI. UIClient non-null is not remote-controller isolation.",
                  ui_side_effects="Actual override fully decoded previously: calls SetPlayerInMatch, registers leave-room delegate, closes room movies, clears task buffers, resets match stats and records metadata. No travel or NetMode write. Duplicate-call idempotence is unproved.",
                  required_scope="Only dedicated loopback smoke account100001, one owner/member, one owned game instance; no peer or remote controller. Runtime controller enforces account count and observes UIN/member/owner scope.",
                  interpretation="Only NM2 enters the pre-existing UI block in addition to NM3; DS1/Standalone0 and all character/loader routing are preserved. An in-match flag or missing a213 alone does not establish playable PVE.",
                  two_client_pve_verified=False)
    (ROOT / "reports/host-ui-candidate-independent-review.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(dict(passed=True, candidate_sha256=sha(candidate.data), guard_cases=cases, changed_bytes=report["changed_bytes"])))


if __name__ == "__main__":
    main()
