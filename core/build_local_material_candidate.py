"""Authorize the original standalone material route for the same local listen PRI.

Only the configured ByPRI branch changes. The legacy branch, original city and
demo clauses, resource calls, watchdog and two-bit diagnostic are preserved.
This is a strict single-owner functional experiment, not a multiplayer release.
"""
import argparse
import json
from pathlib import Path
import struct

import build_listen_candidate as common
import build_local_host_candidate as relocation
import build_object_state_diagnostics as objects
import build_preload_gate_diagnostics as gates
from inspect_local_travel import PackageView
from ue3_script import Decoder

FUNCTION="TGGameReplicationInfo.ProcessCharacterCreation"
BASE_SHA256="a46178b484ed972605f10ef587a8b2e9bd1d257a610fe85c917a8f11123e0fb0"


def skip(expression,package):
    return b"\x18"+struct.pack("<H",objects.measured(expression,package)+1)+expression


def replacement(script,decoder,roots,package):
    compare=next(n for n in decoder.nodes if n["memory"]==432)
    if compare.get("native")!=154 or compare["children"][1]["children"][0].get("value")!=0:
        raise ValueError("Expected exact ByPRI standalone NetMode==0 compare")
    local=next(n for n in roots if n["memory"]>6800 and any(
        c.get("function",{}).get("name")=="IsLocalPlayerPRI"for c in common.walk(n)))
    local=local["children"][0]
    if local["opcode"]!=0x19 or local["children"][0]["member"]["index"]!=29654:
        raise ValueError("Local identity must read this AvatarCharStatus[i].PRI")
    original=script[compare["storage"]:compare["end_storage"]]
    second=bytearray(original)
    constant=compare["children"][1]["children"][0]
    literal=constant["storage"]-compare["storage"]
    if second[literal:literal+2]!=b"\x24\x00":
        raise ValueError("Expected byte NetMode zero literal")
    second[literal+1]=2
    same_local=script[local["storage"]:local["end_storage"]]
    nm2local=b"\x82"+bytes(second)+skip(same_local,package)+b"\x16"
    expanded=b"\x84"+original+skip(nm2local,package)+b"\x16"
    return compare,local,expanded


def build(package):
    base,_=gates.build(package)
    if common.sha(base)!=BASE_SHA256:
        raise ValueError("Base differs from the reviewed actual preload-v2 artifact")
    function=package.function(FUNCTION);start=function["script_offset"];size=function["script_storage_size"]
    script=base[start:start+size];decoder=Decoder(script,package);roots=decoder.decode(function["script_memory_size"])
    compare,local,expanded=replacement(script,decoder,roots,package)
    log=next(n for n in roots if n.get("native")==231 and any(
        c.get("value","").startswith("[PVE-UIMesh] ProcessCharacterCreation LocalPRI DynamicLoad UIMesh=")
        for c in common.walk(n)if isinstance(c.get("value"),str)))
    old_disk=compare["end_storage"]-compare["storage"];old_vm=compare["end_memory"]-compare["memory"]
    added_disk=len(expanded)-old_disk;added_vm=objects.measured(expanded,package)-old_vm
    log_disk=log["end_storage"]-log["storage"];log_vm=log["end_memory"]-log["memory"]
    nops=log_disk-added_disk
    if nops<0 or log_vm-nops!=added_vm:
        raise ValueError("One original log no longer balances the exact storage/reference budget")
    if any(log["memory"]<n.get("target",-1)<log["end_memory"]for n in decoder.nodes):
        raise ValueError("A branch enters the interior of the original log being replaced")
    edits=[(compare["storage"],compare["end_storage"],expanded),
           (log["storage"],log["end_storage"],b"\x0b"*nops)]
    vm_edits=[(compare["memory"],compare["end_memory"],b"x"*(old_vm+added_vm)),
              (log["memory"],log["end_memory"],b"x"*nops)]
    patched=bytearray();cursor=0
    for lo,hi,value in sorted(edits):
        patched+=script[cursor:lo]+value;cursor=hi
    patched+=script[cursor:]
    jumps=[]
    for node in decoder.nodes:
        if "target"not in node:
            continue
        pos=relocation.edit_map(node["storage"],edits)
        target=relocation.edit_map(node["target"],vm_edits)
        struct.pack_into("<H",patched,pos+1,target)
        if target!=node["target"]:
            jumps.append({"old_vm":node["memory"],"old_target":node["target"],"new_target":target})
    if len(patched)!=len(script):
        raise ValueError("PCC storage changed")
    check=Decoder(bytes(patched),package);check.decode(function["script_memory_size"])
    output=bytearray(base);output[start:start+size]=patched
    if {f["script_offset"]for f in package.function_variants(FUNCTION)}!={start}:
        raise ValueError("Both export tables must share this one PCC body")
    return bytes(output),{
        "project":"COOP26","level":"Strict single-owner local listen material authorization; engine pending",
        "source_sha256":common.SOURCE_SHA256,"base_preload_v2_sha256":BASE_SHA256,
        "candidate_sha256":common.sha(output),"bytes":len(output),
        "different_bytes_from_preload_v2":sum(a!=b for a,b in zip(base,output)),
        "function":FUNCTION,"script_offset":start,"storage":size,"vm":function["script_memory_size"],
        "permission":"Only ByPRI branch: (NM0 || (NM2 && same AvatarCharStatus[i].PRI.IsLocalPlayerPRI())) && !samePRI.bIsMMCityPlayer",
        "original_demo_and_ready_cache_alternatives_unchanged":True,"legacy_uid_branch_unchanged":True,
        "same_pri_material_remove_mesh_and_arm_actions_preserved":True,
        "no_loading_or_ready_flags_forced":True,"watchdog_unchanged":True,
        "preload_v2_two_bit_diagnostics_unchanged":True,"strict_single_owner_required":True,
        "guard_storage":[compare["storage"],compare["end_storage"]],"guard_vm":[compare["memory"],compare["end_memory"]],
        "added_guard_storage":added_disk,"added_guard_vm":added_vm,"added_guard_references":(added_vm-added_disk)//4,
        "same_local_expression_storage":[local["storage"],local["end_storage"]],
        "removed_log_storage":[log["storage"],log["end_storage"]],"removed_log_vm":[log["memory"],log["end_memory"]],
        "pure_nops":nops,"new_reference_padding":0,"absolute_jump_updates":jumps,
        "configured_branch_evidence":{"file":"copied Client/TGame/Config/DefaultGame.ini",
            "sha256":"67153ee5993138c690b5b6fa550226c6a1d9cfc5b8e182c393e361bd078f43c5",
            "line":1904,"section":"[UTGame.TGGame]","setting":"bUsePRIComparingDuringPlayerPreload=true",
            "effective_in_process_value_not_directly_read":True},
        "risk":"Original NM0 already calls this native material processor without requiring ready/cache. Its C++ internals are unrecovered; applying that existing action to local NM2 may have different native effects. This experiment does not prove cache completion or native safety.",
        "native_world_verified":False,"two_client_pve_verified":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("package",type=Path)
    parser.add_argument("--output-dir",type=Path,required=True);args=parser.parse_args()
    package=PackageView(args.package);output,report=build(package);directory=args.output_dir.resolve()
    if not directory.is_relative_to(common.PROJECT_SANDBOX.resolve())or directory.exists():
        raise ValueError("Use a fresh private sandbox directory")
    directory.mkdir(parents=True);(directory/"UTGame.local-material.u").write_bytes(output)
    (directory/"UTGame.original.u").write_bytes(package.data)
    if common.sha((directory/"UTGame.local-material.u").read_bytes())!=report["candidate_sha256"]:
        raise ValueError("Candidate readback differs")
    (directory/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
