"""Sample the actual selector and same-PRI local predicate after BeginProcess.

Reuse the reviewed helper and original Start/late sites, with no new timer,
state field or per-tick probe. The exact reviewed functional722 artifact is base.
"""
import argparse
import json
from pathlib import Path
import struct

import build_listen_candidate as common
import build_object_state_diagnostics as objects
import build_preload_gate_diagnostics as gates
import build_zone_diagnostics as zone
from inspect_local_travel import PackageView
from ue3_script import Decoder

BASE_SHA256="722e4fcf49927bdda137a74b6420373ea70c8b0347422505877c3cbf80b7588f"
BASE_PATH=common.PROJECT_SANDBOX/"local-material-candidate-v1/UTGame.local-material.u"


def typed_gri(package):
    return b"\x2e"+zone.ref(29885)+objects.context(objects.inst(-3235),objects.inst(-3401),-3401,package)


def route_mask(package,local_return):
    selector=objects.context(typed_gri(package),b"\x2d"+objects.inst(29627),29627,package)
    local=objects.context(b"\x2e"+zone.ref(39812)+objects.inst(-3265),zone.virtual("IsLocalPlayerPRI",package),local_return,package)
    return b"\x9e\x38\x41"+selector+b"\x94\x38\x41"+local+b"\x24\x01\x16\x16"


def helper(script,function,package,local_return):
    d=Decoder(script,package);roots=d.decode(function["script_memory_size"])
    outer=next(n for n in roots if n["opcode"]==0x19)
    native=outer["children"][1]
    if native.get("function",{}).get("name")!="TGOnlineClient.OnlinRequest_NtfRoleFigureActionReport":
        raise ValueError("Expected the proven native report template")
    args=native["children"]
    arguments=b"".join(script[n["storage"]:n["end_storage"]]for n in args[:2])+route_mask(package,local_return)+b"\x16"
    prefix=bytearray(script[outer["storage"]:native["storage"]])
    struct.pack_into("<H",prefix,outer["children"][0]["end_storage"]-outer["storage"],9+objects.measured(arguments,package))
    report=bytes(prefix)+script[native["storage"]:args[0]["storage"]]+arguments
    conditions=(b"\x77\x2e"+zone.ref(39812)+objects.inst(-3265)+b"\x2a\x16",
                b"\x77"+typed_gri(package)+b"\x2a\x16")
    guards=b"".join(b"\x07\x00\x00"+condition for condition in conditions)
    target=objects.measured(guards+report,package)
    code=bytearray(guards+report+b"\x04\x0b")
    cursor=0
    for condition in conditions:
        struct.pack_into("<H",code,cursor+1,target);cursor+=3+len(condition)
    interior=dict(function,script_storage_size=function["script_storage_size"]-1,script_memory_size=function["script_memory_size"]-1)
    result,padding=zone.balanced(bytes(code),interior,package)
    if padding["unreachable_none_constants"]:
        raise ValueError("The two-boolean helper must use exactly the existing reference budget")
    padding["return_before_padding"]=True
    return result+b"\x53",padding


def build(package,base_path=BASE_PATH):
    if common.sha(package.data)!=common.SOURCE_SHA256:
        raise ValueError("Original source package differs")
    base=Path(base_path).read_bytes()
    if common.sha(base)!=BASE_SHA256 or len(base)!=len(package.data):
        raise ValueError("Use the exact reviewed722 functional base artifact")
    output=bytearray(base)
    # Copy the return-property type from the original same-PRI local context.
    pcc=package.function("TGGameReplicationInfo.ProcessCharacterCreation")
    pd=Decoder(base[pcc["script_offset"]:pcc["script_offset"]+pcc["script_storage_size"]],package);pd.decode(pcc["script_memory_size"])
    local_context=next(n for n in pd.nodes if n["opcode"]==0x19 and n["children"][1].get("function",{}).get("name")=="IsLocalPlayerPRI")
    local_return=local_context["property"]["index"]
    f=package.function(zone.LOCAL_HELPER);start=f["script_offset"];size=f["script_storage_size"]
    patched,padding=helper(base[start:start+size],f,package,local_return)
    output[start:start+size]=patched
    changes=[{"function":f["qualified"],"script_offset":start,"storage":size,"vm":f["script_memory_size"],"padding":padding}]
    f=package.function(gates.START);start=f["script_offset"];size=f["script_storage_size"]
    script=base[start:start+size];decoder=gates.IteratorDecoder(script,package);roots=decoder.decode(f["script_memory_size"])
    async_call=next(n for n in roots if n.get("function",{}).get("name")=="AsyncPreLoadReplicationInfo")
    begin=next(n for n in roots if n.get("function",{}).get("name")=="BeginProcessCharacterData")
    lo,hi=async_call["end_storage"],begin["storage"]
    vm_lo,vm_hi=async_call["end_memory"],begin["memory"]
    if hi-lo!=278 or vm_hi-vm_lo!=298:
        raise ValueError("Expected exact existing one-shot owner-call/NOP block")
    block=script[lo:hi];begin_raw=script[begin["storage"]:begin["end_storage"]]
    if len(begin_raw)!=16 or begin["end_memory"]-begin["memory"]!=20:
        raise ValueError("Expected the original BeginProcess call")
    patched=bytearray(script[:lo]+begin_raw+block+script[begin["end_storage"]:])
    def moved(pos,low,high,end,amount):
        if low<=pos<high:return pos+amount
        if high<=pos<end:return pos-(high-low)
        return pos
    jumps=[]
    for n in decoder.nodes:
        if "target"not in n and "iterator_end"not in n:continue
        pos=moved(n["storage"],lo,hi,begin["end_storage"],len(begin_raw))
        if "target"in n:
            target=moved(n["target"],vm_lo,vm_hi,begin["end_memory"],20)
            struct.pack_into("<H",patched,pos+1,target)
            jumps.append({"old_vm":n["memory"],"old_target":n["target"],"new_target":target})
        if "iterator_end"in n:
            target=moved(n["iterator_end"],vm_lo,vm_hi,begin["end_memory"],20)
            struct.pack_into("<H",patched,n["end_storage"]-2,target)
    check=gates.IteratorDecoder(bytes(patched),package);check.decode(f["script_memory_size"])
    output[start:start+size]=patched
    changes.append({"function":f["qualified"],"script_offset":start,"storage":size,"vm":f["script_memory_size"],
        "old_block_storage":[lo,hi],"old_block_vm":[vm_lo,vm_hi],"old_begin_storage":[begin["storage"],begin["end_storage"]],
        "old_begin_vm":[begin["memory"],begin["end_memory"]],"block_moved_after_original_begin_call":True,"jumps":jumps})
    return bytes(output),{"project":"COOP26","level":"Bounded post-Begin actual route-state snapshots; engine pending",
        "source_sha256":common.SOURCE_SHA256,"base_material_sha256":BASE_SHA256,"candidate_sha256":common.sha(output),
        "bytes":len(output),"different_bytes_from_material":sum(a!=b for a,b in zip(base,output)),"changes":changes,
        "schema":{"key":-239,"item":"PC.PRI.PlayerID","bit0":"actual TGGRI.bUsePRIComparingDuringPlayerPreload",
            "bit1":"same PC.PRI.IsLocalPlayerPRI()","values":"0..3 replace historical ready/cache bits",
            "timer_and_avatar_count_not_sampled":True},
        "guard":"TGPRI(PC.PRI) and TGGRI(PC.WorldInfo.GRI) must both be valid; otherwise direct void Return with no local query/report",
        "phases":"Original StartProcessing qualifying-PRI call now after BeginProcess returns; existing late Show after-233 unchanged. PBP has no Show.",
        "same_owner_pc_pri_association_is_engine_assumption":True,"zero_or_mismatched_identity_not_associated":True,
        "no_tick_probe_new_flag_helper_timer_or_functional_permission":True,
        "original_cache_async_begin_resource_order_preserved":True,"all722_material_and_arm_actions_preserved":True,
        "native_world_verified":False,"two_client_pve_verified":False}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("package",type=Path)
    parser.add_argument("--base-package",type=Path,default=BASE_PATH);parser.add_argument("--output-dir",type=Path,required=True);args=parser.parse_args()
    output,report=build(PackageView(args.package),args.base_package);directory=args.output_dir.resolve()
    if not directory.is_relative_to(common.PROJECT_SANDBOX.resolve())or directory.exists():raise ValueError("Use a fresh private sandbox directory")
    directory.mkdir(parents=True);(directory/"UTGame.character-route.u").write_bytes(output)
    if common.sha((directory/"UTGame.character-route.u").read_bytes())!=report["candidate_sha256"]:raise ValueError("Artifact readback differs")
    (directory/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(report,ensure_ascii=False,indent=2))
