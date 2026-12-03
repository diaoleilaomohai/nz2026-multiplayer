"""Private listen-host initialization experiment based on reviewed v2+logs.

Two narrow guards add local ListenServer=2 behavior. No world/Pawn/GRI/loading
state is forced. DedicatedServer=1 and network Client=3 routing is preserved.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import struct

import build_listen_candidate as listen
import build_loading_diagnostics as diagnostics
from inspect_local_travel import PackageView
from ue3_script import Decoder

PBP="TGPlayerController.PostBeginPlay"
LOADER="TGPlayerController.ServerLoadPlayerCharacter"


def edit_map(position,edits):
    delta=0
    for start,end,replacement in sorted(edits):
        if position<start:
            break
        if start<=position<end:
            if position!=start:
                raise ValueError("A branch points inside a replaced expression/NOP span")
            return start+delta
        delta+=len(replacement)-(end-start)
    return position+delta


def mutate(function,package,script,kind):
    decoder=Decoder(script,package)
    roots=decoder.decode(function["script_memory_size"])
    guard=next(n for n in roots if n["memory"]==(288 if kind=="pbp" else 410))
    compare=guard["children"][0]
    if not (guard["opcode"]==7 and compare.get("native")==154):
        raise ValueError("Expected exact NetMode equality guard")
    left,right,_=compare["children"]
    constant=next(n for n in listen.walk(right) if n["opcode"]==0x24)
    if constant.get("value")!=(3 if kind=="pbp" else 0):
        raise ValueError("Unexpected original NetMode comparison constant")
    if not any(n.get("object",{}).get("name")=="NetMode" for n in listen.walk(left)):
        raise ValueError("Selected guard does not read WorldInfo.NetMode")
    raw_left=script[left["storage"]:left["end_storage"]]
    if kind=="pbp":
        local_name=package.names.index("IsLocalPlayerController")
        operand=b"\x38\x41\x1b"+struct.pack("<II",local_name,0)+b"\x16"
        replacement=b"\x9e"+raw_left+operand+b"\x16"
        # Existing PBP has 28 one-byte NOPs just before the NM_Dedicated branch.
        nop_end=456
        expected_delta=14
        meaning="(int(NetMode) | int(IsLocalPlayerController())) == 3"
    else:
        replacement=b"\x9e"+raw_left+b"\x24\x02\x16"
        nop_end=28
        expected_delta=4
        meaning="(int(NetMode) | 2) == 2, then existing IsLocalPlayerController()"
        next_guard=next(n for n in roots if n["storage"]==guard["end_storage"])
        if not any(n.get("function",{}).get("name")=="IsLocalPlayerController"
                   for n in listen.walk(next_guard)):
            raise ValueError("Loader existing local-controller guard is missing")
    delta=len(replacement)-len(raw_left)
    if delta!=expected_delta or script[nop_end-delta:nop_end]!=b"\x0b"*delta:
        raise ValueError("Reviewed exact NOP budget or expression size differs")
    edits=[(left["storage"],left["end_storage"],replacement),(nop_end-delta,nop_end,b"")]
    # Only value/native/name tokens are added; no serialized UObject references.
    # Consequently both storage and VM deltas are the same number of bytes.
    memory_edits=[(left["memory"],left["end_memory"],b"x"*(left["end_memory"]-left["memory"]+delta))]
    nops=[n for n in roots if n["storage"]==nop_end-delta]
    if len(nops)!=1 or nops[0]["opcode"]!=0x0b:
        raise ValueError("NOP reserve start is not an independent statement")
    memory_edits.append((nops[0]["memory"],nops[0]["memory"]+delta,b""))
    for node in decoder.nodes:
        if "target" in node and nops[0]["memory"]<=node["target"]<nops[0]["memory"]+delta:
            raise ValueError("Existing jump enters the NOP budget being consumed")
    patched=bytearray()
    cursor=0
    for start,end,value in sorted(edits):
        patched+=script[cursor:start]+value
        cursor=end
    patched+=script[cursor:]
    jumps=[]
    for node in decoder.nodes:
        if "target" not in node:
            continue
        pos=edit_map(node["storage"],edits)
        target=edit_map(node["target"],memory_edits)
        struct.pack_into("<H",patched,pos+1,target)
        if target!=node["target"]:
            jumps.append({"old_statement_vm":node["memory"],"old_target":node["target"],"new_target":target})
    if len(patched)!=len(script):
        raise ValueError("Function storage size changed")
    after=Decoder(bytes(patched),package)
    after_roots=after.decode(function["script_memory_size"])
    changed_guard=next(n for n in after_roots if n["memory"]==edit_map(guard["memory"],memory_edits))
    expression=changed_guard["children"][0]
    if expression.get("native")!=154 or expression["children"][0].get("native")!=158:
        raise ValueError("Generated equality/bitwise-OR AST differs")
    if kind=="loader":
        # Original comparison constant becomes 2, replacing the old zero.
        right_after=next(n for n in listen.walk(expression["children"][1]) if n["opcode"]==0x24)
        patched[right_after["storage"]+1]=2
        after=Decoder(bytes(patched),package)
        after_roots=after.decode(function["script_memory_size"])
    # Every existing final/virtual call other than the newly added IsLocalPC
    # must be retained, including all parameters and call order.
    before_calls=[n["function"] for n in decoder.nodes if "function"in n]
    after_calls=[n["function"] for n in after.nodes if "function"in n]
    if kind=="pbp":
        added={"index":package.names.index("IsLocalPlayerController"),"number":0,"name":"IsLocalPlayerController"}
        index=next(i for i,n in enumerate(after_calls) if n==added)
        after_calls.pop(index)
    if before_calls!=after_calls:
        raise ValueError("An existing function invocation changed")
    return bytes(patched),{"function":function["qualified"],"table_offset":function["table_offset"],
                           "serial_offset":function["serial_offset"],"serial_size":function["serial_size"],
                           "script_offset":function["script_offset"],"guard_meaning":meaning,
                           "consumed_nops":delta,"absolute_jump_updates":jumps,
                           "storage_size_unchanged":True,"vm_size_unchanged":True,
                           "all_absolute_jumps_verified":True,"existing_function_calls_preserved":True}


def build(package):
    base,diagnostic_report=diagnostics.build(package,True)
    output=bytearray(base)
    changes=[]
    seen=set()
    for qualified,kind in ((PBP,"pbp"),(LOADER,"loader")):
        for function in package.function_variants(qualified):
            start=function["script_offset"]
            if start in seen:
                continue
            seen.add(start)
            script=bytes(output[start:start+len(function["script"])])
            changed,record=mutate(function,package,script,kind)
            output[start:start+len(script)]=changed
            changes.append(record)
    return bytes(output),{"project":"COOP26","level":"Static local listen-host candidate; no engine/network claim",
                          "original_sha256":listen.SOURCE_SHA256,"base_diagnostics_sha256":listen.sha(base),
                          "candidate_sha256":listen.sha(output),"bytes":len(output),
                          "diagnostic_sites":diagnostic_report["selected_call_sites"],
                          "changed_function_bodies":len(changes),"changes":changes,
                          "different_bytes_from_diagnostic_base":sum(a!=b for a,b in zip(base,output)),
                          "dedicated_and_remote_client_routes_preserved":True,
                          "netmode_writes":False,"loading_gate_bypass":False,
                          "native_world_verified":False,"two_client_pve_verified":False,
                          "limitations":["Adds local ListenServer behavior only; no multi-member ZONE/DS routing implemented.",
                                         "DirectPing behavior and DSInfo 65008 versus listener 7777 remain observed constraints.",
                                         "PVE authority/skills, Pawn/GRI/loading completion require an actual engine run."]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package",type=Path)
    parser.add_argument("--output-dir",type=Path,required=True)
    args=parser.parse_args()
    package=PackageView(args.package)
    candidate,report=build(package)
    directory=args.output_dir.resolve()
    if not directory.is_relative_to(listen.PROJECT_SANDBOX.resolve()) or directory.exists():
        raise ValueError("Choose a fresh private sandbox output")
    directory.mkdir(parents=True)
    (directory/"UTGame.local-host.u").write_bytes(candidate)
    (directory/"UTGame.original.u").write_bytes(package.data)
    if listen.sha((directory/"UTGame.local-host.u").read_bytes())!=report["candidate_sha256"]:
        raise ValueError("Candidate read-back mismatch")
    (directory/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
