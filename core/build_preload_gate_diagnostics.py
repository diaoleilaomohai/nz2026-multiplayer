"""Two bounded preload snapshots using existing no-store helpers and call sites.

Removes the early PBP object-mask call. The existing ShowMoveStats helper now
reports two original native preload queries with PlayerID, once after the
StartProcessing PRI's original Cache/Async calls and at existing late Real.
No resource gate, timer, field, object, exec binding or functional route changes.
"""
import argparse
import json
from pathlib import Path
import struct

import build_arm_fallback_candidate as arms
import build_listen_candidate as common
import build_local_host_candidate as relocation
import build_object_state_diagnostics as objects
import build_zone_diagnostics as zone
from inspect_local_travel import PackageView
from ue3_script import Decoder

BASE_SHA256="7c6cac68a70dc5d28cc14eaff59dbd47e49954e8dfd9cb51b8fd30ea06974d57"
START="TGGameReplicationInfo.StartProcessingCharacterData"


class IteratorDecoder(Decoder):
    """Read only the existing one-expression UE3 iterator token, fail closed."""
    def expr(self):
        if self.data[self.position]!=0x2f:
            return super().expr()
        node={"storage":self.position,"memory":self.memory,"opcode":self.number(1)}
        self.nodes.append(node)
        node["children"]=[self.expr()]
        node["iterator_end"]=self.number(2)
        node.update(end_storage=self.position,end_memory=self.memory)
        return node

    def decode(self,expected_memory=None):
        roots=super().decode(expected_memory)
        boundaries={n["memory"]for n in roots}
        for node in self.nodes:
            if "iterator_end"in node and node["iterator_end"]not in boundaries:
                raise ValueError("Iterator end does not land on a root statement")
        return roots


def gate_mask(package):
    gri=objects.context(objects.inst(-3235),objects.inst(-3401),-3401,package)
    typed_gri=b"\x2e"+zone.ref(29885)+gri
    # The helper's entry guard establishes the exact TGPRI type before either
    # native query. Avoid duplicating casts in both arguments; both read the
    # original PC frame property during the immediately following expression.
    typed_pri=objects.inst(-3265)
    fields=[]
    for name,return_property in (("IsReplicationInfoLoadCompleteByPRI",29724),("IsCacheTextureLoaded",29736)):
        call=zone.virtual(name,package,typed_pri)
        fields.append(b"\x38\x41"+objects.context(typed_gri,call,return_property,package))
    return b"\x9e"+fields[0]+b"\x94"+fields[1]+b"\x24\x01\x16\x16"


def guarded_gate_helper(function,script,package):
    generated,_=objects.rebuild_report(function,script,package,value=gate_mask(package))
    decoder=Decoder(generated,package);roots=decoder.decode(function["script_memory_size"])
    report=generated[:roots[0]["end_storage"]]
    condition=b"\x77\x2e"+zone.ref(39812)+objects.inst(-3265)+b"\x2a\x16"
    guard=b"\x07\x00\x00"+condition
    target=objects.measured(guard+report,package)
    code=bytearray(guard+report+b"\x04\x0b")
    struct.pack_into("<H",code,1,target)
    interior=dict(function,script_storage_size=function["script_storage_size"]-1,
                  script_memory_size=function["script_memory_size"]-1)
    balanced,padding=zone.balanced(bytes(code),interior,package)
    return balanced+b"\x53",padding


def build(package):
    base,_=arms.build(package)
    if common.sha(base)!=BASE_SHA256:
        raise ValueError("Expected exact independently reviewed arm candidate base")
    output=bytearray(base);changes=[]
    f=package.function(zone.LOCAL_HELPER);start=f["script_offset"];size=f["script_storage_size"]
    helper,padding=guarded_gate_helper(f,base[start:start+size],package)
    output[start:start+size]=helper
    changes.append({"function":zone.LOCAL_HELPER,"script_offset":start,"storage":size,"vm":f["script_memory_size"],"padding":padding})
    for f in package.function_variants("TGPlayerController.PostBeginPlay"):
        start=f["script_offset"];script=bytes(output[start:start+f["script_storage_size"]])
        decoder=Decoder(script,package);roots=decoder.decode(f["script_memory_size"])
        call=next(n for n in roots if n.get("function",{}).get("name")=="ShowMoveStats")
        lo,hi=call["storage"],call["end_storage"]
        if hi-lo!=10 or call["end_memory"]!=288:
            raise ValueError("Expected exact PBP early snapshot call")
        output[start+lo:start+hi]=b"\x0b"*10
        changes.append({"function":f["qualified"],"script_offset":start,"mutation_storage":[lo,hi],"effect":"Remove early query; leave entry NM stage and original UI behavior"})
    f=package.function(START);start=f["script_offset"];size=f["script_storage_size"]
    script=base[start:start+size];decoder=IteratorDecoder(script,package);roots=decoder.decode(f["script_memory_size"])
    logs=[next(n for n in roots if n["memory"]==vm)for vm in (237,478)]
    if any(n.get("native")!=231 for n in logs):
        raise ValueError("Expected exact existing PRIArray and PRI diagnostic log slots")
    async_call=next(n for n in roots if n.get("function",{}).get("name")=="AsyncPreLoadReplicationInfo")
    begin=next(n for n in roots if n.get("function",{}).get("name")=="BeginProcessCharacterData")
    if async_call["end_storage"]!=begin["storage"]:
        raise ValueError("Original Cache/Async/Begin resource order differs")
    if package.object_name(-3229)!="Owner" or package.object_name(package.imports[3228][4])!="Actor":
        raise ValueError("Expected Actor.Owner import reference")
    owner=objects.context(b"\x00"+zone.ref(29756),objects.inst(-3229),-3229,package)
    # PRI.Owner's declared Actor is type-checked before calling a PC helper.
    # Null/cast failure skips the whole void call; absent signal is not false.
    call=objects.context(b"\x2e"+zone.ref(16045)+owner,zone.virtual("ShowMoveStats",package),0,package)
    call_decoder=Decoder(call,package);call_decoder.decode()
    old_storage=sum(n["end_storage"]-n["storage"]for n in logs)
    old_vm=sum(n["end_memory"]-n["memory"]for n in logs)
    nops=old_storage-len(call)
    if nops<0 or call_decoder.memory+nops!=old_vm:
        raise ValueError("Combined two-log reference/storage budget no longer fits the safe owner context")
    inserted=call+b"\x0b"*nops
    position=async_call["end_storage"];memory_position=async_call["end_memory"]
    edits=[(n["storage"],n["end_storage"],b"")for n in logs]+[(position,position,inserted)]
    memory_edits=[(n["memory"],n["end_memory"],b"")for n in logs]+[(memory_position,memory_position,b"x"*old_vm)]
    patched=bytearray();cursor=0
    for lo,hi,replacement in sorted(edits):
        patched+=script[cursor:lo]+replacement;cursor=hi
    patched+=script[cursor:]
    branch_updates=[]
    for node in decoder.nodes:
        if any(n["storage"]<=node["storage"]<n["end_storage"]for n in logs):
            continue
        pos=relocation.edit_map(node["storage"],edits)
        if "target"in node:
            target=relocation.edit_map(node["target"],memory_edits)
            struct.pack_into("<H",patched,pos+1,target)
            branch_updates.append({"kind":"jump","old_vm":node["memory"],"old_target":node["target"],"new_target":target})
        if "iterator_end"in node:
            target=relocation.edit_map(node["iterator_end"],memory_edits)
            # Existing iterator has one expression then the two-byte target.
            target_position=relocation.edit_map(node["end_storage"]-2,edits)
            struct.pack_into("<H",patched,target_position,target)
            branch_updates.append({"kind":"iterator_end","old_vm":node["memory"],"old_target":node["iterator_end"],"new_target":target})
    if len(patched)!=len(script):
        raise ValueError("StartProcessing storage size changed")
    check=IteratorDecoder(bytes(patched),package);check.decode(f["script_memory_size"])
    output[start:start+size]=patched
    if {v["script_offset"]for v in package.function_variants(START)}!={start}:
        raise ValueError("Expected both tables to share the same StartProcessing body")
    changes.append({"function":START,"script_offset":start,"storage":size,"vm":f["script_memory_size"],
                    "removed_log_storage":[[n["storage"],n["end_storage"]]for n in logs],
                    "original_insertion_storage":position,"original_insertion_vm":memory_position,
                    "inserted_storage":len(inserted),"inserted_vm":old_vm,"pure_nops":nops,
                    "safe_owner_call_references":5,"branch_updates":branch_updates})
    return bytes(output),{"project":"COOP26","level":"Bounded preload query snapshots; no resource-gate bypass",
        "source_sha256":common.SOURCE_SHA256,"base_arm_sha256":BASE_SHA256,"candidate_sha256":common.sha(output),
        "bytes":len(output),"different_bytes_from_arm":sum(a!=b for a,b in zip(base,output)),"changes":changes,
        "schema":{"key":-239,"item":"PC.PRI.PlayerID","bit0":"IsReplicationInfoLoadCompleteByPRI(TGPRI)",
                  "bit1":"IsCacheTextureLoaded(TGPRI)","prior_schema":"Object-state mask historical; new values0..3 are preload query bits"},
        "phases":"Once original StartProcessing PRI loop after Cache+Async and before BeginProcess, via checked TGPC(PRI.Owner); late existing -233 then Show helper. PBP early Show removed, -230 NM preserved.",
        "identity_limits":["Same-owner helper reads PC.PRI; Engine PRI.Owner/PC.PRI consistency is assumed and output PID plus adjacent UIN must be checked. Unknown/zero or mismatched identities cannot be merged.",
                           "Helper entry requires TGPRI(PC.PRI)!=None before either native query; absent/wrong-class PRI returns without reporting, never converts native(None) into a false-ready reading.",
                           "PRI.Owner missing or not TGPC gives no once snapshot; absence does not establish unexecuted code or false readiness.",
                           "Early false after Async is expected during loading and is not a failure cause by itself.",
                           "These two native queries are already called repeatedly by the original process loop; their C++ internals/specific side effects were not recovered."],
        "all_resource_calls_arguments_and_order_preserved":True,"no_new_timer_flag_exec_object":True,
        "all_loading_cache_watchdog_gates_unchanged":True,"strict_single_owner_experiment":True,
        "native_world_verified":False,"two_client_pve_verified":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("package",type=Path)
    parser.add_argument("--output-dir",type=Path,required=True);args=parser.parse_args()
    package=PackageView(args.package);output,report=build(package);directory=args.output_dir.resolve()
    if not directory.is_relative_to(common.PROJECT_SANDBOX.resolve())or directory.exists():
        raise ValueError("Use a fresh private sandbox directory")
    directory.mkdir(parents=True);(directory/"UTGame.preload-gates.u").write_bytes(output)
    (directory/"UTGame.original.u").write_bytes(package.data)
    if common.sha((directory/"UTGame.preload-gates.u").read_bytes())!=report["candidate_sha256"]:
        raise ValueError("Candidate readback differs")
    (directory/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
