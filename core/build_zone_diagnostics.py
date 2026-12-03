"""One-shot authenticated ZONE stage probes for the private v3 experiment.

Reuses two unbound exec diagnostics only inside this exact-hash test package.
The shipped server logs keys [-240,-200] without updating persistent state.
No Tick/timer probes, credential reads, packet injection or loading-state force.
"""
import argparse
import copy
import json
from pathlib import Path
import struct

import build_local_host_candidate as host
import build_listen_candidate as common
import build_loading_diagnostics as diagnostics
from inspect_local_travel import PackageView
from ue3_script import Decoder

MODE_HELPER="TGPlayerController.SetLightEnvironment"
LOCAL_HELPER="TGPlayerController.ShowMoveStats"
SITES={"TGPlayerController.PostBeginPlay":(-230,"[meixuanfu Loading] PlayerController PostBeginPlay "),
       "TGPlayerController.ServerLoadPlayerCharacter":(-231,"OnlineDS.QueryPlayerInfo("),
       "TGPlayerController.CharacterProcessingComplete":(-232,"[meiuxanfu Loading] CharacterProcessingComplete set timer"),
       "TGPlayerController.RealCharacterProcessingComplete":(-233,"lokey RealCharacterProcessingComplete set bInitialProcessingComplete true")}


def ref(index):
    return struct.pack("<i",index)


def virtual(name,package,arguments=b""):
    return b"\x1b"+struct.pack("<II",package.names.index(name),0)+arguments+b"\x16"


def integer(value):
    return b"\x1d"+struct.pack("<i",value)


def node_bytes(script,node):
    return script[node["storage"]:node["end_storage"]]


def balanced(code,function,package):
    decoder=Decoder(code,package)
    roots=decoder.decode()
    missing_storage=function["script_storage_size"]-len(code)
    missing_memory=function["script_memory_size"]-decoder.memory
    if (missing_memory-missing_storage)%4:
        raise ValueError("Object-reference VM budget is not integral")
    refs=(missing_memory-missing_storage)//4
    nops=missing_storage-refs*5
    if refs<0 or nops<0:
        raise ValueError("Diagnostic expression exceeds exact original VM/storage budget")
    # Reference-width padding must never execute: ProcessInternal may pass a
    # null Result sink to root expressions. Only an unconditional void Return
    # immediately before this padding permits reference-bearing fill bytes.
    if refs and not (roots and roots[-1]["opcode"]==0x04
                    and roots[-1]["children"][0]["opcode"]==0x0b):
        raise ValueError("Reference-width padding requires a preceding void Return")
    result=code+b"\x20\x00\x00\x00\x00"*refs+b"\x0b"*nops
    check=Decoder(result,package)
    check.decode(function["script_memory_size"])
    return result,{"unreachable_none_constants":refs,"nops":nops,
                   "return_before_padding":bool(refs)}


def move_local_probe(script,function,package):
    """Move the existing 10-byte void call from entry to the actual PBP guard.

    Storage and VM deltas match because the moved virtual call has no object
    references. A branch to the old guard enters the moved probe first; all
    remaining original root/child coordinates relocate systematically.
    """
    decoder=Decoder(script,package)
    roots=decoder.decode(function["script_memory_size"])
    call=next(n for n in roots if n.get("function",{}).get("name")=="ShowMoveStats")
    guard=next(n for n in roots if n["memory"]==288)
    if guard["opcode"]!=0x07 or guard["children"][0].get("native")!=154:
        raise ValueError("Expected exact PBP UIClient-non-null guarded equality")
    a,b,c=call["storage"],call["end_storage"],guard["storage"]
    av,bv,cv=call["memory"],call["end_memory"],guard["memory"]
    width=b-a
    if (a,b)!=(15,25) or bv-av!=width or width!=10:
        raise ValueError("Expected entry no-reference virtual call")
    moved=bytearray(script[:a]+script[b:c]+script[a:b]+script[c:])

    def relocate(position,lo,hi,destination,target=False):
        if lo<=position<hi:
            raise ValueError("Original branch enters the moved probe")
        if hi<=position<destination or (target and position==destination):
            return position-width
        return position

    updates=[]
    for node in decoder.nodes:
        if "target" not in node:
            continue
        position=relocate(node["storage"],a,b,c)
        target=relocate(node["target"],av,bv,cv,True)
        struct.pack_into("<H",moved,position+1,target)
        if target!=node["target"]:
            updates.append({"old_statement_vm":node["memory"],"old_target":node["target"],
                            "new_target":target})
    after=Decoder(bytes(moved),package)
    after_roots=after.decode(function["script_memory_size"])
    moved_call=next(n for n in after_roots if n.get("function",{}).get("name")=="ShowMoveStats")
    actual_guard=next(n for n in after_roots if n["memory"]==cv)
    if moved_call["end_memory"]!=actual_guard["memory"] or actual_guard["opcode"]!=0x07:
        raise ValueError("LocalPC probe is not immediately before the actual guard")
    return bytes(moved),{"source_storage":[a,b],"affected_storage":[a,c],
                         "destination_storage":moved_call["storage"],
                         "destination_memory":moved_call["memory"],"guard_memory":cv,
                         "absolute_jump_updates":updates,
                         "only_ui_client_non_none_path_reports_local":True}


def build(package):
    base,base_report=host.build(package)
    output=bytearray(base)
    helpers=[]
    changes=[]
    # Recover the existing proven native authenticated report expression.
    init=package.function_variants("TGGame.InitGame")[-1]
    decoder=Decoder(init["script"],package)
    roots=decoder.decode(init["script_memory_size"])
    template=next(n for n in roots if n["memory"]==1369)
    prefix=init["script"][template["storage"]:template["children"][1]["children"][0]["storage"]]
    # Rebuild only the already-proven native call's three arguments.
    # Outer context skip includes EX_FinalFunction(1)+object reference(8)
    # plus all arguments/EOP. The original proven expression uses 71=9+62.
    native_call=template["children"][1]
    prefix=init["script"][template["storage"]:native_call["storage"]]
    native_header=init["script"][native_call["storage"]:native_call["children"][0]["storage"]]
    mode_expr=b"\x38\x3a\x19\x01"+ref(-3235)+b"\x09\x00"+ref(-804)+b"\x00\x01"+ref(-804)
    helper_specs=[(MODE_HELPER,b"\x00"+ref(12519),mode_expr),
                  (LOCAL_HELPER,integer(-239),b"\x38\x41"+virtual("IsLocalPlayerController",package))]
    for qualified,key,value in helper_specs:
        function=package.function(qualified)
        # Global TGOnlineClient expression is copied byte-for-byte from the
        # existing InitGame positive channel. Its context must skip the new args.
        arguments=integer(540)+key+value+b"\x16"
        args_decoder=Decoder(arguments,package)
        args_decoder.decode()
        pre=bytearray(prefix)
        # Outer EX_Context: object expression then uint16 skip at this offset.
        outer_skip=template["children"][0]["end_storage"]-template["storage"]
        struct.pack_into("<H",pre,outer_skip,9+args_decoder.memory)
        code=bytes(pre)+native_header+arguments
        # Return is copied from the original void-function tail and executes
        # immediately after report. All reference-width padding is unreachable.
        size=function["script_storage_size"]
        memory=function["script_memory_size"]
        if function["script"][-3:]!=b"\x04\x0b\x53":
            raise ValueError("Expected original helper void Return/EndOfScript tail")
        interior=dict(function,script_storage_size=size-1,script_memory_size=memory-1)
        body,padding=balanced(code+b"\x04\x0b",interior,package)
        body+=b"\x53"
        check=Decoder(body,package)
        check.decode(memory)
        output[function["script_offset"]:function["script_offset"]+size]=body
        helpers.append({"function":qualified,"serial_offset":function["serial_offset"],
                        "script_offset":function["script_offset"],"storage":size,"vm":memory,
                        "padding":padding,"key_source":"parameter I" if qualified==MODE_HELPER else -239,
                        "value":"actual NetMode" if qualified==MODE_HELPER else "actual IsLocalPlayerController"})
    # Confirm there are no current package Virtual/Final calls to either helper.
    for qualified in (MODE_HELPER,LOCAL_HELPER):
        function=package.function(qualified)
        name=qualified.split(".")[-1]
        needles=(b"\x1b"+struct.pack("<II",package.names.index(name),0),b"\x1c"+ref(function["index"]))
        owners=[]
        for e in package.exports:
            row=e["row"]
            if package.object_name(row[0])!="Function":
                continue
            blob=package.data[row[9]:row[9]+row[8]]
            if any(needle in blob for needle in needles):
                owners.append(package.path_of(e["index"]))
        if owners:
            raise ValueError(f"Exec diagnostic helper already has bytecode callers: {owners}")
    seen=set()
    for qualified,(key,prefix_text) in SITES.items():
        for function in package.function_variants(qualified):
            start=function["script_offset"]
            if start in seen:
                continue
            seen.add(start)
            script=bytes(output[start:start+function["script_storage_size"]])
            decoder=Decoder(script,package)
            roots=decoder.decode(function["script_memory_size"])
            log=next(n for n in decoder.nodes if n.get("native")==232
                     and any(x.get("value")==prefix_text for x in common.walk(n)))
            # The v3 log converter left a trailing one-byte NOP. Include it so
            # the complete original log statement's VM/storage envelope remains.
            stop=log["end_storage"]+1
            if script[stop-1]!=0x0b:
                raise ValueError("Expected diagnostic log envelope has changed")
            code=virtual("SetLightEnvironment",package,integer(key))
            if qualified.endswith("PostBeginPlay"):
                code+=virtual("ShowMoveStats",package)
            if qualified.endswith("ServerLoadPlayerCharacter"):
                # Original failure log is immediately followed by void Return.
                # Duplicate that Return before padding; leave its original
                # location intact so every existing branch target is preserved.
                if script[stop:stop+2]!=b"\x04\x0b":
                    raise ValueError("Query-failure envelope is no longer followed by void Return")
                code+=b"\x04\x0b"
            envelope={"script_storage_size":stop-log["storage"],
                      "script_memory_size":log["end_memory"]+1-log["memory"]}
            replacement,padding=balanced(code,envelope,package)
            script=script[:log["storage"]]+replacement+script[stop:]
            check=Decoder(script,package)
            check.decode(function["script_memory_size"])
            output[start:start+len(script)]=script
            record={"function":qualified,"script_offset":start,"stage_key":key,
                    "envelope_storage":[log["storage"],stop],"padding":padding}
            if qualified.endswith("PostBeginPlay"):
                script,movement=move_local_probe(script,function,package)
                output[start:start+len(script)]=script
                record["local_probe_movement"]=movement
            changes.append(record)
    # Positive control is the already-working InitGame report. Only its key
    # changes; existing value ModeId and item MapId are preserved.
    for function in package.function_variants("TGGame.InitGame"):
        start=function["script_offset"]
        script=bytes(output[start:start+function["script_storage_size"]])
        decoder=Decoder(script,package)
        decoder.decode(function["script_memory_size"])
        constant=next(n for n in decoder.nodes if n.get("value")==-221)
        struct.pack_into("<i",output,start+constant["storage"]+1,-229)
        changes.append({"function":"TGGame.InitGame","script_offset":start,"positive_control_key":-229,
                        "value":"existing ModeId","item":"existing MapId"})
    return bytes(output),{"project":"COOP26","level":"No-store authenticated ZONE stage probes; engine runtime pending",
                          "source_sha256":common.SOURCE_SHA256,"base_v3_sha256":common.sha(base),
                          "candidate_sha256":common.sha(output),"bytes":len(output),
                          "different_bytes_from_v3":sum(a!=b for a,b in zip(base,output)),
                          "helpers":helpers,"sites":changes,"keys":{"-229":"InitGame positive control ModeId",
                          "-230":"PBP entered: actual NetMode","-231":"ServerLoad QueryInfo failure: actual NetMode",
                          "-232":"CharacterProcessingComplete ordinary/non-challenge 0.1-second timer branch: actual NetMode",
                          "-233":"RealCharacterProcessingComplete: actual NetMode","-239":"PBP actual localPC immediately before the real guard, after Super/setup; only UIClient!=None path"},
                          "item":540,"all_vm_storage_lengths_preserved":True,"all_absolute_jumps_verified":True,
                          "helpers_have_no_existing_bytecode_callers":True,"no_tick_or_timer_probe":True,
                          "native_world_verified":False,"two_client_pve_verified":False,
                          "limitations":["Only the isolated exact-hash experiment package reuses two exec diagnostics.",
                                         "Normal input configs have no bindings for either helper; manual exec behavior is replaced only in this private test package.",
                                         "Key -232 is only the ordinary/non-challenge timer branch; challenge GRI uses its existing five-second branch without that probe.",
                                         "Absent new stage probes with a received positive control means those sites/helper still require investigation; it does not establish unexecuted game code."]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package",type=Path)
    parser.add_argument("--output-dir",type=Path,required=True)
    args=parser.parse_args()
    package=PackageView(args.package)
    output,report=build(package)
    directory=args.output_dir.resolve()
    if not directory.is_relative_to(common.PROJECT_SANDBOX.resolve())or directory.exists():
        raise ValueError("Use a fresh private sandbox directory")
    directory.mkdir(parents=True)
    (directory/"UTGame.zone-probes.u").write_bytes(output)
    (directory/"UTGame.original.u").write_bytes(package.data)
    if common.sha((directory/"UTGame.zone-probes.u").read_bytes())!=report["candidate_sha256"]:
        raise ValueError("Candidate readback differs")
    (directory/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
