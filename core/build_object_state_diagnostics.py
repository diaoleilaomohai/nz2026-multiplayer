"""Read-only controller object state at two existing authenticated probe sites.

Reuses the two independently reviewed unbound diagnostic helpers. No header,
formal parameter, exec binding, timer, game state, controller or Pawn is added.
Items on NM stage reports become this PC's parsed test UIN; mask item is PRI
PlayerID. Zero identity is unassociated and never evidence of the same object.
"""
import argparse
import json
from pathlib import Path
import struct

import build_host_ui_candidate as host_ui
import build_listen_candidate as common
import build_zone_diagnostics as zone
from inspect_local_travel import PackageView
from ue3_script import Decoder

BASE_SHA256="0baba026a48c8af157dd02ad2978dc2012fe8f82597bba79bec2439b0a64627c"
BITS={"0":"Player != None","1":"LocalPlayer(Player) != None","2":"Pawn != None",
      "3":"PlayerReplicationInfo != None","4":"WorldInfo.GRI != None",
      "5":"UTGameReplicationInfo(WorldInfo.GRI).bFindFirstPlayer; null/cast failure defaults false",
      "6":"bInitialProcessingComplete (late site is before its original true assignment)"}


def inst(index):
    return b"\x01"+zone.ref(index)


def measured(code,package):
    decoder=Decoder(code,package)
    decoder.decode()
    return decoder.memory


def context(obj,expression,property_index,package):
    # Copy the standard EX_Context operand shape and independently derive its
    # skip from the full expression. Null objects skip the dereference and use
    # the explicit property type to produce a cleared result of the right kind.
    return (b"\x19"+obj+struct.pack("<H",measured(expression,package))
            +zone.ref(property_index)+b"\x00"+expression)


def nonnull(expression):
    return b"\x38\x41\x77"+expression+b"\x2a\x16"


def state_expressions(package):
    gri=context(inst(-3235),inst(-3401),-3401,package)
    utgri=b"\x2e"+zone.ref(27266)+gri
    first=context(utgri,b"\x2d"+inst(27185),27185,package)
    fields=[nonnull(inst(-3345)),nonnull(b"\x2e"+zone.ref(-948)+inst(-3345)),
            nonnull(inst(-3262)),nonnull(inst(-3265)),nonnull(gri),
            b"\x38\x41"+first,b"\x38\x41\x2d"+inst(143772)]
    mask=fields[0]
    for bit,field in enumerate(fields[1:],1):
        shifted=b"\x94"+field+b"\x24"+bytes([bit])+b"\x16"
        mask=b"\x9e"+mask+shifted+b"\x16"
    playerid=context(inst(-3265),inst(-3097),-3097,package)
    tgpri=b"\x2e"+zone.ref(39812)+inst(-3265)
    uin=b"\x38\x4a"+context(tgpri,inst(159602),159602,package)
    return mask,playerid,uin


def rebuild_report(function,script,package,item=None,value=None):
    decoder=Decoder(script,package)
    roots=decoder.decode(function["script_memory_size"])
    outer=roots[0]
    native=outer["children"][1]
    if outer["opcode"]!=0x19 or native.get("function",{}).get("name")!="TGOnlineClient.OnlinRequest_NtfRoleFigureActionReport":
        raise ValueError("Expected proven authenticated native report template")
    arguments=native["children"]
    args=b"".join((item if index==0 and item is not None else
                    value if index==2 and value is not None else
                    script[node["storage"]:node["end_storage"]])
                   for index,node in enumerate(arguments))
    prefix=bytearray(script[:native["storage"]])
    struct.pack_into("<H",prefix,outer["children"][0]["end_storage"],9+measured(args,package))
    header=script[native["storage"]:arguments[0]["storage"]]
    code=bytes(prefix)+header+args+b"\x04\x0b"
    interior=dict(function,script_storage_size=function["script_storage_size"]-1,
                  script_memory_size=function["script_memory_size"]-1)
    balanced,padding=zone.balanced(code,interior,package)
    result=balanced+b"\x53"
    check=Decoder(result,package)
    check.decode(function["script_memory_size"])
    return result,padding


def build(package):
    base,_=host_ui.build(package)
    if common.sha(base)!=BASE_SHA256:
        raise ValueError("Base is not the exact independently reviewed one-owner UI experiment")
    # Explicit type references are checked against current tables before use.
    expected={27266:"UTGameReplicationInfo",27185:"UTGameReplicationInfo.bFindFirstPlayer",
              39812:"TGPlayerReplicationInfo",159602:"TGPlayerReplicationInfo.Uin",
              143772:"TGPlayerController.bInitialProcessingComplete"}
    for index,name in expected.items():
        if package.path_of(index)!=name:
            raise ValueError("State property/class reference differs: "+name)
    output=bytearray(base)
    mask,playerid,uin=state_expressions(package)
    helpers=[]
    for qualified,item,value in ((zone.MODE_HELPER,uin,None),(zone.LOCAL_HELPER,playerid,mask)):
        function=package.function(qualified)
        start=function["script_offset"];size=function["script_storage_size"]
        script,padding=rebuild_report(function,base[start:start+size],package,item,value)
        output[start:start+size]=script
        helpers.append({"function":qualified,"script_offset":start,"storage":size,
                        "vm":function["script_memory_size"],"padding":padding,
                        "item":"this PC's TGPRI.Uin parsed as int" if qualified==zone.MODE_HELPER else "this PC's PRI.PlayerID",
                        "value":"actual NetMode" if qualified==zone.MODE_HELPER else "seven-bit object-state mask"})
    # The existing RealComplete log envelope already reports NM at -233. Add
    # one void helper call inside its existing NOP reserve, leaving both the
    # original initial-complete assignment and every address beyond it intact.
    function=package.function("TGPlayerController.RealCharacterProcessingComplete")
    start=function["script_offset"];size=function["script_storage_size"]
    script=base[start:start+size]
    decoder=Decoder(script,package);roots=decoder.decode(function["script_memory_size"])
    report=next(n for n in roots if n.get("function",{}).get("name")=="SetLightEnvironment")
    if report["children"][0].get("value")!=-233:
        raise ValueError("Expected exact RealComplete NM stage")
    position=report["end_storage"]
    call=zone.virtual("ShowMoveStats",package)
    if len(call)!=10 or script[position:position+10]!=b"\x0b"*10:
        raise ValueError("Expected existing ten-byte no-reference NOP reserve")
    script=script[:position]+call+script[position+10:]
    check=Decoder(script,package);check.decode(function["script_memory_size"])
    output[start:start+size]=script
    return bytes(output),{
        "project":"COOP26","level":"Read-only two-time controller object diagnostics; engine outcome pending",
        "source_sha256":common.SOURCE_SHA256,"base_host_ui_sha256":BASE_SHA256,
        "candidate_sha256":common.sha(output),"bytes":len(output),
        "different_bytes_from_host_ui":sum(a!=b for a,b in zip(base,output)),
        "helpers":helpers,"late_callsite":{"function":function["qualified"],"script_offset":start,
            "mutation_storage":[position,position+10],"phase":"immediately after existing -233, before initial-complete true write"},
        "mask_key":-239,"mask_bits":BITS,
        "phase_association":"PBP entry -230(UIN,NM) precedes existing guard-adjacent mask(PlayerID,state). Late -233(UIN,NM) immediately precedes mask(PlayerID,state). Do not merge controller observations when either identity is zero or the identities disagree.",
        "identity_limit":"UIN/PlayerID plus exact same-self helper call ordering associates observations for this single-owner experiment; these are not native object addresses. An empty identity cannot prove that two observations describe the same controller.",
        "report_item_change":"All SetLightEnvironment NM stage items become parsed PC.TGPRI.Uin (0 when absent/unparsable), not map540; InitGame positive control stays item540/key-229.",
        "all_function_headers_tables_vm_storage_unchanged":True,"no_property_writes_added":True,
        "no_new_helper_or_exec_binding":True,"no_tick_timer_added":True,
        "required_runtime":"Existing single-owner UI experiment guard; original180 config restored; no endpoint observer and no new functional state changes",
        "native_world_verified":False,"two_client_pve_verified":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package",type=Path)
    parser.add_argument("--output-dir",type=Path,required=True)
    args=parser.parse_args();package=PackageView(args.package)
    output,report=build(package);directory=args.output_dir.resolve()
    if not directory.is_relative_to(common.PROJECT_SANDBOX.resolve())or directory.exists():
        raise ValueError("Use a fresh private sandbox directory")
    directory.mkdir(parents=True)
    (directory/"UTGame.object-state.u").write_bytes(output)
    (directory/"UTGame.original.u").write_bytes(package.data)
    if common.sha((directory/"UTGame.object-state.u").read_bytes())!=report["candidate_sha256"]:
        raise ValueError("Candidate readback differs")
    (directory/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
