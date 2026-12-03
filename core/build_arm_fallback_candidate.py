"""Extend the installed local-player arm resource load to a listen host.

Only the existing NM0/local-PRI fallback that dynamically loads the requested
ArmMeshName is extended to NM0/NM2. Existing demo behavior, local identity,
replication/cache gates, watchdog, setters and all state diagnostics remain.
"""
import argparse
import json
from pathlib import Path
import struct

import build_listen_candidate as common
import build_local_host_candidate as relocation
import build_object_state_diagnostics as states
from inspect_local_travel import PackageView
from ue3_script import Decoder

FUNCTION="TGGameReplicationInfo.ProcessCharacterCreation"
BASE_SHA256="b18d0d6b85cffc3d04aa8fd1a577094daee9ae5f272f3a710c718938bcb59e17"


def build(package):
    base,_=states.build(package)
    if common.sha(base)!=BASE_SHA256:
        raise ValueError("Base is not the exact reviewed object-state candidate")
    output=bytearray(base)
    function=package.function(FUNCTION)
    start=function["script_offset"];size=function["script_storage_size"]
    script=base[start:start+size]
    decoder=Decoder(script,package);roots=decoder.decode(function["script_memory_size"])
    guard=next(n for n in roots if n["memory"]==6829)
    local=next(n for n in roots if n["memory"]==6870)
    compare=guard["children"][0]
    if guard["opcode"]!=7 or compare.get("native")!=154:
        raise ValueError("Expected exact installed standalone fallback guard")
    left,right,eop=compare["children"]
    if right.get("cast")!=58 or right["children"][0].get("value")!=0:
        raise ValueError("Expected original NM0 comparison")
    if not any(n.get("object",{}).get("name")=="NetMode"for n in common.walk(left)):
        raise ValueError("Fallback no longer reads WorldInfo.NetMode")
    if not any(n.get("function",{}).get("name")=="IsLocalPlayerPRI"for n in common.walk(local)):
        raise ValueError("Original local-PRI identity guard is missing")
    if guard["target"]!=4978 or local["target"]!=4978:
        raise ValueError("Original denied path differs")
    load=next(n for n in roots if n["memory"]==4930)
    if not any(n.get("function",{}).get("name")=="DynamicLoadObject"for n in common.walk(load)):
        raise ValueError("Fallback no longer dynamically loads the actual arm resource")
    raw=script[left["storage"]:left["end_storage"]]
    replacement=b"\x9e"+raw+b"\x24\x02\x16"
    reserve=next(n for n in roots if n["memory"]==4899)
    nop_start=reserve["storage"]
    if script[nop_start:nop_start+4]!=b"\x0b"*4:
        raise ValueError("Existing root NOP reserve differs")
    if any(reserve["memory"]<=n.get("target",-1)<reserve["memory"]+4 for n in decoder.nodes):
        raise ValueError("A branch enters the four NOP bytes being consumed")
    edits=[(left["storage"],left["end_storage"],replacement),(nop_start,nop_start+4,b"")]
    memory_edits=[(left["memory"],left["end_memory"],b"x"*(left["end_memory"]-left["memory"]+4)),
                  (reserve["memory"],reserve["memory"]+4,b"")]
    patched=bytearray();cursor=0
    for lo,hi,value in sorted(edits):
        patched+=script[cursor:lo]+value;cursor=hi
    patched+=script[cursor:]
    jumps=[]
    for node in decoder.nodes:
        if "target"not in node:
            continue
        position=relocation.edit_map(node["storage"],edits)
        target=relocation.edit_map(node["target"],memory_edits)
        struct.pack_into("<H",patched,position+1,target)
        if target!=node["target"]:
            jumps.append({"old_statement_vm":node["memory"],"old_target":node["target"],"new_target":target})
    # The original right-side byte literal0 becomes2 after all relocation.
    constant=right["children"][0]
    constant_position=relocation.edit_map(constant["storage"],edits)
    if patched[constant_position:constant_position+2]!=b"\x24\x00":
        raise ValueError("Relocated original comparison constant differs")
    patched[constant_position+1]=2
    if len(patched)!=len(script):
        raise ValueError("Function storage size changed")
    after=Decoder(bytes(patched),package);after.decode(function["script_memory_size"])
    output[start:start+size]=patched
    variants={f["script_offset"]for f in package.function_variants(FUNCTION)}
    if variants!={start}:
        raise ValueError("Expected both export tables to share the one reviewed body")
    return bytes(output),{
        "project":"COOP26","level":"Local listen-host requested arm resource loading; engine pending",
        "source_sha256":common.SOURCE_SHA256,"base_object_state_sha256":BASE_SHA256,
        "candidate_sha256":common.sha(output),"bytes":len(output),
        "different_bytes_from_object_state":sum(a!=b for a,b in zip(base,output)),
        "function":FUNCTION,"script_offset":start,"storage":size,"vm":function["script_memory_size"],
        "guard_meaning":"(int(NetMode)|2)==2 then unchanged AvatarPRI.IsLocalPlayerPRI; NM0/NM2 local only",
        "edits_storage":[{"start":lo,"end":hi,"replacement_bytes":len(value)}for lo,hi,value in sorted(edits)],
        "comparison_constant_storage":constant_position,"consumed_root_nops":4,
        "absolute_jump_updates":jumps,"both_tables_share_one_body":True,
        "resource_action":"Existing DynamicLoadObject(ArmMeshName,class SkeletalMesh), followed by original SetFirstPersonArmInfo",
        "replication_cache_readiness_and_watchdog_unchanged":True,
        "local_pri_and_demo_guards_preserved":True,"no_loading_flags_forced":True,
        "diagnostics_preserved":True,"strict_single_owner_experiment":True,
        "success_requires":"Real playable target PVE world with Pawn/first-player state and independent socket evidence; a non-null arm mesh alone is insufficient",
        "native_world_verified":False,"two_client_pve_verified":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("package",type=Path)
    parser.add_argument("--output-dir",type=Path,required=True);args=parser.parse_args()
    package=PackageView(args.package);output,report=build(package);directory=args.output_dir.resolve()
    if not directory.is_relative_to(common.PROJECT_SANDBOX.resolve())or directory.exists():
        raise ValueError("Use a fresh private sandbox directory")
    directory.mkdir(parents=True)
    (directory/"UTGame.arm-fallback.u").write_bytes(output)
    (directory/"UTGame.original.u").write_bytes(package.data)
    if common.sha((directory/"UTGame.arm-fallback.u").read_bytes())!=report["candidate_sha256"]:
        raise ValueError("Candidate readback differs")
    (directory/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
