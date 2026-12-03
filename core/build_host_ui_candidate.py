"""Strictly single-owner private listen-host UI initialization experiment.

The process-global UI needs the original StartMatch/SetInMatch block even when
the early ListenServer controller's native IsLocalPlayerController is false.
This is not a multiplayer-safe controller identity guard. ServerLoad and all
character/local-controller routing remain byte-identical to reviewed probe v3.
"""
import argparse
import json
from pathlib import Path

import build_listen_candidate as common
import build_zone_diagnostics as probes
from inspect_local_travel import PackageView
from ue3_script import Decoder


PROBE_V3_SHA256="f3fd30688770467f2d2cf9ea3279bb8e229e84700ba988b527594fac75c31a8c"
PBP="TGPlayerController.PostBeginPlay"


def build(package):
    base,probe_report=probes.build(package)
    if common.sha(base)!=PROBE_V3_SHA256:
        raise ValueError("Base is not the independently reviewed probe v3")
    output=bytearray(base)
    changes=[]
    for function in package.function_variants(PBP):
        start=function["script_offset"]
        script=base[start:start+function["script_storage_size"]]
        decoder=Decoder(script,package)
        roots=decoder.decode(function["script_memory_size"])
        guard=next(n for n in roots if n["memory"]==288)
        compare=guard["children"][0]
        integer_or=compare["children"][0]
        local=integer_or["children"][1]
        if guard["opcode"]!=7 or compare.get("native")!=154 or integer_or.get("native")!=158:
            raise ValueError("Expected reviewed PBP equality/OR guard")
        if local.get("cast")!=65 or local["children"][0].get("function",{}).get("name")!="IsLocalPlayerController":
            raise ValueError("Expected native LocalPC operand")
        lo,hi,end=local["storage"],local["end_storage"],guard["end_storage"]
        replacement=b"\x24\x01"
        missing=hi-lo-len(replacement)
        if missing!=10 or local["end_memory"]-local["memory"]!=12:
            raise ValueError("Exact no-reference operand budget differs")
        # Pad after the complete branch expression, never inside a parameter
        # list. Its false target and all subsequent statements retain addresses.
        patched=script[:lo]+replacement+script[hi:end]+b"\x0b"*missing+script[end:]
        if len(patched)!=len(script):
            raise ValueError("Storage length changed")
        after=Decoder(patched,package)
        after_roots=after.decode(function["script_memory_size"])
        new_guard=next(n for n in after_roots if n["memory"]==288)
        if new_guard["target"]!=guard["target"] or new_guard["end_memory"]+10!=guard["end_memory"]:
            raise ValueError("Guard envelope or false destination changed")
        if any(n.get("target",-1)>guard["memory"] and n["target"]<guard["end_memory"]for n in roots):
            raise ValueError("Existing branch enters the guard being replaced")
        output[start:start+len(patched)]=patched
        changes.append({"function":PBP,"script_offset":start,
                        "guard_storage":[guard["storage"],guard["end_storage"]],
                        "guard_memory":[288,guard["end_memory"]],
                        "old_operand_storage":[lo,hi],"nop_bytes_after_expression":10,
                        "meaning":"(int(NetMode) | 1) == 3; only NM2 and NM3",
                        "all_other_statement_addresses_unchanged":True,
                        "false_target_unchanged":guard["target"]})
    if len(changes)!=2:
        raise ValueError("Expected two distinct PBP export bodies")
    return bytes(output),{
        "project":"COOP26","level":"Strictly one-owner private host UI experiment; runtime pending",
        "source_sha256":common.SOURCE_SHA256,"base_probe_v3_sha256":PROBE_V3_SHA256,
        "candidate_sha256":common.sha(output),"bytes":len(output),
        "different_bytes_from_probe_v3":sum(a!=b for a,b in zip(base,output)),
        "changes":changes,"required_runtime_constraints":[
            "Existing local-match-smoke path enforces exactly one room owner/member",
            "Only this owned graphical host instance runs the candidate; no peer/remote controller test",
            "Map540/Mode260/Sub4097 real room trigger; keep authenticated probes and independent process/UDP observation"],
        "all_character_and_loader_bytes_unchanged":True,
        "all_probe_sites_retained":True,"native_localpc_report_retained":True,
        "identity_limitation":"UIRoot.GetSceneClient is shared process UI, so UIClient!=None does not isolate future remote controllers. This NM2 UI gate is experimental and must not become the product multiplayer identity guard.",
        "success_requires":"Actual playable target PVE world; absence of a213 alone is insufficient",
        "native_world_verified":False,"two_client_pve_verified":False,
        "probe_keys":probe_report["keys"]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package",type=Path)
    parser.add_argument("--output-dir",type=Path,required=True)
    args=parser.parse_args()
    package=PackageView(args.package)
    output,report=build(package)
    directory=args.output_dir.resolve()
    if not directory.is_relative_to(common.PROJECT_SANDBOX.resolve()) or directory.exists():
        raise ValueError("Choose a fresh private sandbox directory")
    directory.mkdir(parents=True)
    (directory/"UTGame.host-ui.u").write_bytes(output)
    (directory/"UTGame.original.u").write_bytes(package.data)
    if common.sha((directory/"UTGame.host-ui.u").read_bytes())!=report["candidate_sha256"]:
        raise ValueError("Candidate readback differs")
    (directory/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
