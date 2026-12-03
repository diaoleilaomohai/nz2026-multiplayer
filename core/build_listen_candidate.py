"""Build a reversible, same-size NZ26 local-room listen experiment privately.

Only the exact reviewed UTGame.u hash is supported. Both serialized function
variants are checked. No original game file, active sandbox package, package
table, import, export offset, serialized function size or VM size is changed.
This candidate has not demonstrated a NetDriver or multiplayer PVE.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct

from inspect_local_travel import PackageView
from ue3_script import Decoder

SOURCE_SHA256="3cb93b6907601755cea433a6bc7406e7f5ad64d89353f355f38dfc93ffaf748b"
SOURCE_SIZE=115973244
PROJECT_SANDBOX=Path(__file__).resolve().parents[1]/"sandbox"
TRAVEL="TGOnlineMultiGameRoom.TGOnlineDelegateHandler_NotifyStartMatch"
INIT="TGGame.InitGame"
EXTRA_OPTIONS=b"?listen?MaxPlayers=8?Port=55108"
LOCAL_OPTIONS=b"?NZLocalRoom=1?NZRoomMode="
EXPECTED_VARIANTS={TRAVEL:{(0x2fa23c,0x63343ae,6700),(0x63ca056,0x6e81aea,6880)},
                   INIT:{(0x44f380,0x6335dda,1302),(0x651f19a,0x6e99631,1483)}}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def walk(node):
    yield node
    for child in node.get("children",[]):
        yield from walk(child)


def decode(function,package,script=None):
    decoder=Decoder(function["script"] if script is None else script,package)
    roots=decoder.decode(function["script_memory_size"])
    return decoder,roots


def travel_change(function,package):
    decoder,roots=decode(function,package)
    script=function["script"]
    by_memory={n["memory"]:n for n in roots}
    log=by_memory[7778]
    assign=by_memory[7810]
    finish=by_memory[8557]
    if not (log.get("native")==232 and assign["opcode"]==0x0f
            and finish["opcode"]==6 and finish["target"]==7778):
        raise ValueError("Reviewed travel control-flow anchors differ")
    if not any(n.get("function",{}).get("index")==-2447 for n in decoder.nodes):
        raise ValueError("Reviewed LocalPlayer.Actor.ConsoleCommand call is missing")
    literal=[n for n in walk(assign) if n.get("value")==LOCAL_OPTIONS.decode()]
    if len(literal)!=1:
        raise ValueError("Expected one local-room URL literal in the command assignment")
    literal=literal[0]
    amount=len(EXTRA_OPTIONS)
    block_start=log["storage"]
    block_end=finish["end_storage"]
    reserve_start=block_start-amount
    if script[reserve_start:block_start] != b"\x0b"*amount:
        raise ValueError("Reviewed adjacent NOP reserve is missing")
    if any(n.get("target") is not None and log["memory"]<=n["target"]<literal["memory"]
           and n["target"] not in (7778,7810) for n in decoder.nodes):
        raise ValueError("Unexpected incoming jump to the relocated prefix")
    # Move the nonbranching URL prefix earlier into existing NOPs. Its added
    # ASCII literal bytes consume exactly that reserve, leaving every operand
    # after the enlarged literal at its original storage and VM position.
    body=script[block_start:block_end]
    local=literal["storage"]-block_start+1
    if body[local:local+len(LOCAL_OPTIONS)]!=LOCAL_OPTIONS:
        raise ValueError("URL string operand boundary differs")
    body=body[:local]+EXTRA_OPTIONS+body[local:]
    patched=bytearray(script)
    patched[reserve_start:block_end]=body
    jump_changes=[]
    for node in decoder.nodes:
        if "target" not in node:
            continue
        storage=node["storage"]
        if block_start<=storage<literal["storage"]:
            storage-=amount
        target=node["target"]
        if log["memory"]<=target<literal["memory"]:
            target-=amount
        if target!=node["target"]:
            struct.pack_into("<H",patched,storage+1,target)
            jump_changes.append({"statement_vm":node["memory"],"old_target":node["target"],
                                 "new_target":target,"operand_storage":storage+1})
    if len(jump_changes)!=2 or len(patched)!=len(script):
        raise ValueError("Unexpected relocation size or incoming-jump count")
    after,after_roots=decode(function,package,bytes(patched))
    before_values=[n["value"] for n in decoder.nodes if n["opcode"]==0x1f]
    after_values=[n["value"] for n in after.nodes if n["opcode"]==0x1f]
    expected=[EXTRA_OPTIONS.decode()+v if v==LOCAL_OPTIONS.decode() else v for v in before_values]
    if after_values!=expected:
        raise ValueError("An unrelated string operand changed")
    # All existing root statements outside the relocated prefix stay at their
    # original VM/storage positions. The two rewritten jumps are separately
    # checked above; post-literal AST nodes preserve their positions too.
    old_after=[(n["storage"],n["memory"],n["opcode"]) for n in decoder.nodes
               if n["storage"]>=literal["end_storage"]]
    new_after=[(n["storage"],n["memory"],n["opcode"]) for n in after.nodes
               if n["storage"]>=literal["end_storage"]]
    if old_after!=new_after:
        raise ValueError("Post-literal bytecode positions shifted")
    return bytes(patched),{"kind":"travel_url", "serial_offset":function["serial_offset"],
                           "script_offset":function["script_offset"],
                           "reserved_nops_consumed":amount,
                           "script_block":[reserve_start,block_end],"jump_changes":jump_changes,
                           "all_original_nz_options_preserved":True,
                           "decoded_vm_size_before":decoder.memory,"decoded_vm_size_after":after.memory,
                           "all_absolute_jump_targets_verified":True}


def init_change(function,package):
    decoder,roots=decode(function,package)
    guard=[n for n in roots if n["memory"]==123]
    if len(guard)!=1 or guard[0]["opcode"]!=7:
        raise ValueError("Reviewed local initialization guard differs")
    compare=guard[0]["children"][0]
    fields=list(walk(compare))
    netmode=[n for n in fields if n.get("object",{}).get("name")=="NetMode"]
    constant=[n for n in fields if n["opcode"]==0x24]
    if not (compare.get("native")==0x9a and len(netmode)==1 and len(constant)==1
            and constant[0]["value"]==0):
        raise ValueError("Expected integer equality of WorldInfo.NetMode and zero")
    next_guard=next(n for n in roots if n["storage"]==guard[0]["end_storage"])
    if not any(n.get("value")=="NZLocalRoom" for n in walk(next_guard)):
        raise ValueError("The next guard is not the explicit local-room opt-in")
    patched=bytearray(function["script"])
    # UE3 integer native 154 is ==; 150 is <, independently visible in the
    # actual IsFinishTrain for-loop (i < MatchInfoList.Length). Permit authority
    # Standalone=0, DedicatedServer=1 and ListenServer=2; Client=3 fails.
    patched[compare["storage"]]=0x96
    patched[constant[0]["storage"]+1]=3
    after,_=decode(function,package,bytes(patched))
    if any(n["opcode"] in (0x0f,0x14) and any(x.get("object",{}).get("name")=="NetMode"
           for x in walk(n.get("children",[{}])[0])) for n in roots):
        raise ValueError("Unexpected WorldInfo.NetMode write in InitGame")
    return bytes(patched),{"kind":"local_room_init_authority_guard",
                           "serial_offset":function["serial_offset"],"script_offset":function["script_offset"],
                           "changed_storage_offsets":[compare["storage"],constant[0]["storage"]+1],
                           "before":"WorldInfo.NetMode == 0", "after":"WorldInfo.NetMode < 3",
                           "nzlocalroom_opt_in_preserved":True,"netmode_writes":False,
                           "decoded_vm_size_before":decoder.memory,"decoded_vm_size_after":after.memory,
                           "all_absolute_jump_targets_verified":True}


def build(package):
    source=package.data
    if len(source)!=SOURCE_SIZE or sha(source)!=SOURCE_SHA256:
        raise ValueError("UTGame.u is not the exact reviewed v105 baseline; no candidate was built")
    output=bytearray(source)
    changes=[]
    allowed=set()
    for qualified,change_function in ((TRAVEL,travel_change),(INIT,init_change)):
        variants=package.function_variants(qualified)
        actual={(f["table_offset"],f["serial_offset"],f["serial_size"]) for f in variants}
        if actual!=EXPECTED_VARIANTS[qualified]:
            raise ValueError(f"Reviewed two-table function variants differ for {qualified}: {actual}")
        for function in variants:
            script,record=change_function(function,package)
            start=function["script_offset"]
            output[start:start+len(script)]=script
            allowed.update(range(start,start+len(script)))
            record.update(function=qualified,table_offset=function["table_offset"],
                          function_serial_size=function["serial_size"],
                          original_function_sha256=function["body_sha256"],
                          candidate_script_sha256=sha(script))
            changes.append(record)
    differences=[i for i,(a,b) in enumerate(zip(source,output)) if a!=b]
    if not differences or any(i not in allowed for i in differences) or len(output)!=len(source):
        raise ValueError("Candidate changed bytes outside the four reviewed scripts")
    report={"project":"COOP26","level":"Static verified candidate; no engine or multiplayer claim",
            "source_sha256":SOURCE_SHA256,"candidate_sha256":sha(output),"bytes":len(output),
            "added_options":EXTRA_OPTIONS.decode(),"function_variants_changed":len(changes),
            "different_bytes":len(differences),"serialized_size_unchanged":True,
            "all_package_tables_and_non_target_exports_unchanged":True,
            "all_function_vm_sizes_unchanged":True,"changes":changes,
            "source_not_modified":True,"native_world_verified":False,"two_client_pve_verified":False,
            "limitations":["Normal room start notification must really execute; forced training is a separate route.",
                           "The protected package header selecting an export table was not decoded; both variants are patched.",
                           "Native engine listen/port behavior remains unverified until an actual run.",
                           "Local-room initialization is extended to server authority, but other standalone-only or dedicated-only PVE functions remain unverified.",
                           "Port 55108 is fixed for this bounded candidate; monitor all owned UDP endpoints too."]}
    return bytes(output),report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package",type=Path)
    parser.add_argument("--output-dir",type=Path,required=True)
    args=parser.parse_args()
    package=PackageView(args.package)
    candidate,report=build(package)
    directory=args.output_dir.resolve()
    if not directory.is_relative_to(PROJECT_SANDBOX.resolve()) or directory.exists():
        raise ValueError("Choose a fresh physical output directory inside the project sandbox")
    directory.mkdir(parents=True)
    original=directory/"UTGame.original.u"
    patched=directory/"UTGame.listen.u"
    original.write_bytes(package.data)
    patched.write_bytes(candidate)
    if sha(original.read_bytes())!=SOURCE_SHA256 or sha(patched.read_bytes())!=report["candidate_sha256"]:
        raise ValueError("Candidate/rollback artifact read-back hash mismatch")
    report.update(original_private=str(original),candidate_private=str(patched),
                  rollback="Restore UTGame.original.u only to the stopped experiment's physical package overlay; verify source_sha256.")
    (directory/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
