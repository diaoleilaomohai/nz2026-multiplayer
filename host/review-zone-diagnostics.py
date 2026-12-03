"""Independently review the fixed private ZONE-probe artifact against v3.

Reads artifacts only. Does not import the candidate builder or run the game.
The bytecode reader is shared; mutation masks and expression checks are separate.
"""
from datetime import datetime, timezone
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core"))
from inspect_local_travel import PackageView
from ue3_script import Decoder


def sha(data):
    return hashlib.sha256(data).hexdigest()


def parse(package, function):
    decoder = Decoder(function["script"], package)
    roots = decoder.decode(function["script_memory_size"])
    return decoder, roots


def semantic(node):
    return {key: ([semantic(x) for x in value] if key == "children" else value)
            for key, value in node.items()
            if key not in ("storage", "memory", "end_storage", "end_memory")}


def offsets(data, needle):
    found = []
    start = 0
    while (start := data.find(needle, start)) >= 0:
        found.append(start)
        start += 1
    return found


def control_flow(roots):
    by_vm = {node["memory"]: node for node in roots}
    edges = {}
    for vm, node in by_vm.items():
        if node["opcode"] in (0x04, 0x08, 0x53):
            following = []
        elif node["opcode"] == 0x06:
            following = [node["target"]]
        elif node["opcode"] == 0x07:
            following = [node["target"], node["end_memory"]]
        else:
            following = [node["end_memory"]]
        edges[vm] = [target for target in following if target in by_vm]
    def reachable(start):
        visited = set()
        pending = list(start)
        while pending:
            vm = pending.pop()
            if vm not in visited:
                visited.add(vm)
                pending.extend(edges[vm])
        return visited
    return by_vm, edges, reachable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "reports/zone-probes-v3-independent-review.json")
    options = parser.parse_args()
    original = PackageView(Path(r"E:\夸克\NZ2026\本体\NZ26\Client\TGame\CookedPC\UTGame.u"))
    base = PackageView(ROOT / "sandbox/local-host-candidate-v1/UTGame.local-host.u")
    probe = PackageView(options.candidate)
    assert sha(original.data) == "3cb93b6907601755cea433a6bc7406e7f5ad64d89353f355f38dfc93ffaf748b"
    assert sha(base.data) == "28b0bf4647048c7237eddf43d983efec5973626729cc69db4406b6300f5262c4"
    assert sha(probe.data) == options.sha256.lower()
    assert len(base.data) == len(probe.data) == 115973244
    allowed = set()
    evidence = []
    helper_calls = {"SetLightEnvironment": [], "ShowMoveStats": []}
    positive_contexts = []
    for old in base.function_variants("TGGame.InitGame"):
        current = next(f for f in probe.function_variants(old["qualified"])
                       if f["script_offset"] == old["script_offset"])
        od, _ = parse(base, old)
        nd, _ = parse(probe, current)
        old_key = next(n for n in od.nodes if n.get("value") == -221)
        new_key = next(n for n in nd.nodes if n.get("value") == -229)
        assert old_key["storage"] == new_key["storage"]
        lo = old["script_offset"] + old_key["storage"] + 1
        allowed.update(range(lo, lo + 4))
        old_report = next(n for n in od.nodes if n.get("function", {}).get("name") ==
                          "TGOnlineClient.OnlinRequest_NtfRoleFigureActionReport")
        new_report = next(n for n in nd.nodes if n.get("function", {}).get("name") ==
                          "TGOnlineClient.OnlinRequest_NtfRoleFigureActionReport")
        assert semantic(old_report["children"][0]) == semantic(new_report["children"][0])
        assert semantic(old_report["children"][2]) == semantic(new_report["children"][2])
        positive_contexts.append(next(n for n in nd.nodes if n["memory"] == 1369))
        evidence.append(dict(function=old["qualified"], script_offset=old["script_offset"],
                             change="Only int32 key -221 to -229; actual MapId and ModeId preserved"))
    for name in ("SetLightEnvironment", "ShowMoveStats"):
        current = probe.function("TGPlayerController." + name)
        old = base.function(current["qualified"])
        assert current["script_memory_size"] == old["script_memory_size"]
        assert current["script_storage_size"] == old["script_storage_size"]
        decoder, roots = parse(probe, current)
        assert roots[0]["opcode"] == 0x19
        assert semantic(roots[0]["children"][0]) == semantic(positive_contexts[-1]["children"][0])
        report = roots[0]["children"][1]
        assert report["function"]["name"] == "TGOnlineClient.OnlinRequest_NtfRoleFigureActionReport"
        # Match the shipped, working InitGame EX_Context: the skip covers
        # the complete FinalFunction expression, including its nine VM-byte header.
        assert roots[0]["skip"] == report["end_memory"] - report["memory"]
        args = report["children"]
        assert args[0].get("value") == 540 and args[-1]["opcode"] == 0x16 and len(args) == 4
        if name == "SetLightEnvironment":
            assert args[1]["opcode"] == 0 and args[1]["object"]["name"] == current["qualified"] + ".I"
            assert args[2]["opcode"] == 0x38 and args[2]["cast"] == 0x3a
            context = args[2]["children"][0]
            assert context["opcode"] == 0x19
            assert context["skip"] == 9
            assert [n["object"]["name"] for n in context["children"]] == ["WorldInfo", "NetMode"]
            meaning = "item540, key parameter I, ByteToInt(WorldInfo.NetMode)"
        else:
            assert args[1].get("value") == -239
            assert args[2]["opcode"] == 0x38 and args[2]["cast"] == 0x41
            call = args[2]["children"][0]
            assert call["opcode"] == 0x1b and call["function"]["name"] == "IsLocalPlayerController"
            meaning = "item540, key-239, BoolToInt(IsLocalPlayerController())"
        assert roots[1]["opcode"] == 4 and roots[1]["children"][0]["opcode"] == 11
        assert roots[-1]["opcode"] == 0x53
        assert all(n["opcode"] == 11 or (n["opcode"] == 32 and n["object"]["index"] == 0)
                   for n in roots[2:-1])
        by_vm, edges, reachable = control_flow(roots)
        live = reachable([0])
        assert live == {roots[0]["memory"], roots[1]["memory"]}
        assert not any(n["opcode"] == 32 for n in roots if n["memory"] in live)
        assert len([n for n in decoder.nodes if n.get("function", {}).get("name") == report["function"]["name"]]) == 1
        allowed.update(range(current["script_offset"], current["script_offset"] + len(current["script"])))
        evidence.append(dict(function=current["qualified"], script_offset=current["script_offset"],
                             storage=len(current["script"]), vm=current["script_memory_size"], arguments=meaning,
                             no_branch_timer_state_assignment=True, one_native_report=True,
                             reachable_root_opcodes=[n["opcode"] for n in roots if n["memory"] in live],
                             padding_unreachable_after_return=True))
        virtual = b"\x1b" + struct.pack("<II", original.names.index(name), 0)
        final = b"\x1c" + struct.pack("<i", current["index"])
        assert not offsets(original.data, virtual) and not offsets(original.data, final)
    sites = [("PostBeginPlay", 0, 56, -230), ("ServerLoadPlayerCharacter", 119, 181, -231),
             ("CharacterProcessingComplete", 94, 156, -232), ("RealCharacterProcessingComplete", 79, 157, -233)]
    reviewed_scripts = set()
    for name, lo, hi, key in sites:
        for current in probe.function_variants("TGPlayerController." + name):
            if current["script_offset"] in reviewed_scripts:
                continue
            reviewed_scripts.add(current["script_offset"])
            old = next(f for f in base.function_variants(current["qualified"])
                       if f["script_offset"] == current["script_offset"])
            od, _ = parse(base, old)
            nd, roots = parse(probe, current)
            by_vm, edges, reachable = control_flow(roots)
            live = reachable([0])
            assert next(n for n in od.nodes if n["storage"] == lo)["native"] == 232
            if name == "PostBeginPlay":
                # Independently rebuild the final reorder against fixed v3;
                # no builder/movement manifest is imported or trusted.
                old_guard = next(n for n in od.nodes if n["memory"] == 288)
                guard_storage = old_guard["storage"]
                calls = [n for n in roots if n.get("function", {}).get("name") in helper_calls]
                assert [n["memory"] for n in calls] == [0, 278]
                first = current["script"][calls[0]["storage"]:calls[0]["end_storage"]]
                second = current["script"][calls[1]["storage"]:calls[1]["end_storage"]]
                assert len(first) == 15 and len(second) == 10
                expected = bytearray(first + b"\x0b" * 31 + old["script"][56:guard_storage]
                                     + second + old["script"][guard_storage:])
                target_updates = []
                for node in od.nodes:
                    if "target" not in node:
                        continue
                    assert not (0 <= node["target"] < 56), "Unexpected jump into replaced entry log"
                    position = node["storage"] - (10 if 56 <= node["storage"] < guard_storage else 0)
                    target = node["target"] - (10 if 56 <= node["target"] <= 288 else 0)
                    struct.pack_into("<H", expected, position + 1, target)
                    if target != node["target"]:
                        target_updates.append([node["memory"], node["target"], target])
                assert current["script"] == bytes(expected), "Unexpected byte outside precise PBP reorder"
                actual_guard = next(n for n in roots if n["memory"] == 288)
                assert semantic(actual_guard) == semantic(old_guard)
                assert calls[1]["end_memory"] == actual_guard["memory"]
                assert next(n for n in roots if n["memory"] == 157)["function"]["name"] == "PostBeginPlay"
                # The preceding original UIClient test skips both probe and
                # original guard when false, matching the same original path.
                ui_test = next(n for n in roots if n["memory"] == 263)
                assert ui_test["opcode"] == 7 and ui_test["target"] == 600 and ui_test["end_memory"] == 278
                allowed.update(range(current["script_offset"], current["script_offset"] + len(current["script"])))
                evidence.append(dict(function=current["qualified"], script_offset=current["script_offset"],
                                     precise_full_script_reorder_verified=True, stage_key=key,
                                     mode_probe_vm=0, local_probe_vm=278, guard_vm=288, super_vm=[157,167],
                                     local_probe_only_on_ui_client_path=True, jump_target_updates=target_updates))
            else:
                calls = [n for n in roots if lo <= n["storage"] < hi and n["opcode"] == 0x1b]
            assert [n["function"]["name"] for n in calls] == ["SetLightEnvironment"] + (["ShowMoveStats"] if name == "PostBeginPlay" else [])
            assert calls[0]["children"][0].get("value") == key
            assert -240 <= key <= -200
            for call in calls:
                helper_calls[call["function"]["name"]].append(current["script_offset"] + call["storage"])
                assert call["memory"] in live
                assert call["memory"] not in reachable(edges[call["memory"]]), "Diagnostic call occurs in a cycle"
            assert not any(n["opcode"] == 32 and n["memory"] in live
                           for n in roots if lo <= n["storage"] < hi), "Reachable added ObjectConst with discarded result"
            assert old["script_memory_size"] == current["script_memory_size"]
            assert old["script_storage_size"] == current["script_storage_size"]
            allowed.update(range(current["script_offset"] + lo, current["script_offset"] + hi))
            if name != "PostBeginPlay":
                evidence.append(dict(function=current["qualified"], script_offset=current["script_offset"],
                                     envelope=[lo, hi], stage_key=key, full_vm_and_jumps_valid=True))
    for name, expected in helper_calls.items():
        virtual = b"\x1b" + struct.pack("<II", probe.names.index(name), 0)
        assert offsets(probe.data, virtual) == sorted(expected), (name, offsets(probe.data, virtual), sorted(expected))
    differences = {i for i, (a, b) in enumerate(zip(base.data, probe.data)) if a != b}
    assert differences and differences <= allowed
    config_paths = [original.path.parents[1] / "Config" / name for name in
                    ("DefaultInput.ini", "DefaultInputDefaults.ini", "DefaultGearInput.ini")]
    game_root = original.path.parents[3]
    config_decoder = game_root / "rate_tool/rate_switch.py"
    sys.path.insert(0, str(ROOT / "core/deps"))
    spec = importlib.util.spec_from_file_location("coop26_review_readonly_config", config_decoder)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    config_evidence = []
    for path in config_paths:
        data = path.read_bytes()
        plain = module.decrypt_container(data)
        text = plain.decode("utf-16") if plain.startswith((b"\xff\xfe", b"\xfe\xff")) else plain.decode("utf8", "replace")
        assert all(name.encode() not in plain and name.encode("utf-16-le") not in plain for name in helper_calls)
        assert all(name.casefold() not in text.casefold() for name in helper_calls)
        config_evidence.append(dict(file=path.name, sha256=sha(data), decrypted=True, helper_names_present=False))
    server = (ROOT / "sandbox/host-pve-01/Server/nzserver-gm.exe").read_bytes()
    assert sha(server) == "4ab06df2ad48ba515019cb9bdd702f2fb8168f637a42a0c5512e5d97848fe709"
    from inspect_go import GoPE
    from capstone.x86_const import X86_OP_IMM
    binary = GoPE(ROOT / "sandbox/host-pve-01/Server/nzserver-gm.exe")
    branch_start, branch_end = 0x1405ce0cf, 0x1405ce23b
    branch = list(binary.disasm.disasm(binary.data[binary.fileoff(branch_start):binary.fileoff(branch_end)], branch_start))
    assert branch[0].mnemonic == "lea" and branch[0].op_str == "rdx, [rax + 0xf0]"
    assert branch[3].mnemonic == "cmp" and branch[3].op_str == "rdx, 0x28"
    assert branch[4].mnemonic == "ja" and branch[-1].mnemonic == "ret"
    calls = [dict(address=hex(n.address), target=binary.symbol(n.operands[0].imm)) for n in branch
             if n.mnemonic == "call" and n.operands[0].type == X86_OP_IMM]
    assert [n["target"] for n in calls] == ["runtime.convT64", "runtime.mapaccess1_faststr", "runtime.convT64",
                                           "runtime.mapaccess1_faststr", "log.(*Logger).output"]
    report = dict(project="COOP26", at_utc=datetime.now(timezone.utc).isoformat(), passed=True,
                  level="Independent fixed-artifact static review; real engine pending", candidate_sha256=sha(probe.data),
                  base_v3_sha256=sha(base.data), source_sha256=sha(original.data), different_bytes=len(differences),
                  exact_difference_mask_verified=True, headers_tables_other_bytes_unchanged=True,
                  changed_script_count=len(evidence), functions=evidence,
                  original_whole_package_virtual_final_helper_callers=0, new_helper_calls=helper_calls,
                  input_config_checks=config_evidence,
                  server_no_store=dict(binary_sha256=sha(server), command="0xa017",
                                       condition="Unsigned(key+240)<=40, i.e. -240<=key<=-200 inclusive",
                                       branch="0x1405ce0cf..0x1405ce23a",
                                       actual_direct_calls=calls,
                                       behavior="Read item/key/value; format local-evidence log; log.(*Logger).output; return handled. No store/reportLocalMatch call on this branch.",
                                       exclusion="key-260 and reserved large negative settlement range route elsewhere; none emitted by these callsites"),
                  limitations=["Existing exec helper behavior is replaced only inside this private test artifact. No normal input binding or package Virtual/Final caller was found; unknown native callers cannot be excluded statically.",
                               "Reports use the established authenticated TGOnlineClient native call; no new wire injector or authentication bypass.",
                               "One report per reached callsite per invocation; no new Tick, repeating timer or game-state assignment. Existing function invocations may repeat.",
                               "-231 observes OnlineDS==None OR QueryPlayerInfo failure, not ServerLoad entry; absence does not prove that function did not execute.",
                               "-232 observes only ordinary/nonChallenge 0.1s timer branch. Challenge GRI takes the unchanged 5s branch without this probe.",
                               "-233 occurs immediately before the existing completion flag write; probe itself does not write that flag. Missing probes require investigation even when -229 positive control arrives."])
    output = options.output
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    print(json.dumps(dict(passed=True, candidate_sha256=sha(probe.data), changed_script_count=len(evidence), different_bytes=len(differences))))


if __name__ == "__main__":
    main()
