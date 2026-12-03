"""Validate actual guard ASTs and native semantics independently of a game run."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import re
import struct

import build_local_host_candidate as candidate
import build_listen_candidate as listen
from inspect_local_travel import PackageView
from ue3_script import Decoder


def value(node,mode,local):
    op=node["opcode"]
    children=[n for n in node.get("children",[]) if n["opcode"]!=0x16]
    if op==0x24:
        return node["value"]
    if op==0x01 and node["object"]["name"]=="NetMode":
        return mode
    if op==0x19:
        return value(children[-1],mode,local)
    if op==0x38:
        assert node["cast"] in (0x3a,0x41)
        return int(value(children[0],mode,local))
    if op==0x1b and node["function"]["name"]=="IsLocalPlayerController":
        return local
    if node.get("native")==154:
        return value(children[0],mode,local)==value(children[1],mode,local)
    if node.get("native")==158:
        return value(children[0],mode,local)|value(children[1],mode,local)
    raise AssertionError(node)


def verify(package):
    output,report=candidate.build(package)
    comparisons=0
    for qualified,kind in ((candidate.PBP,"pbp"),(candidate.LOADER,"loader")):
        for function in package.function_variants(qualified):
            start=function["script_offset"]
            script=output[start:start+len(function["script"])]
            decoder=Decoder(script,package)
            roots=decoder.decode(function["script_memory_size"])
            native=next(n for n in decoder.nodes if n.get("native")==158)
            comparison=next(n for n in decoder.nodes if n.get("native")==154
                            and n["storage"]<=native["storage"]<n["end_storage"])
            for mode in range(256):
                for local in (False,True):
                    actual=value(comparison,mode,local)
                    expected=(mode==3 or mode==2 and local) if kind=="pbp" else mode in (0,2)
                    assert actual==expected,(qualified,mode,local)
                    if kind=="loader":
                        assert (actual and local)==(mode in (0,2) and local)
                    comparisons+=1
    # Independent native 158 proof: current function containing `int | (1<<n)`.
    function=package.function("TGOnlineClient.GetClientCustonRedBadgeBit")
    decoder=Decoder(function["script"],package)
    roots=decoder.decode(function["script_memory_size"])
    actual_or=roots[0]["children"][1]
    assert actual_or["native"]==158 and actual_or["children"][1]["native"]==148
    data=package.data
    term="flag = IN_FlagValue | (0x01<<int(IN_RedBadgeFlagType));".encode("utf-16-le")
    assert data.find(term)>=0
    # Independent BoolToInt 65 proof: actual original `?SpectatorOnly=int(bool)`
    # URL construction and its embedded source.
    f=package.function_variants(listen.TRAVEL)[-1]
    decoder=Decoder(f["script"],package)
    roots=decoder.decode(f["script_memory_size"])
    spectator=next(n for n in decoder.nodes if n.get("value")=="?SpectatorOnly=")
    statement=next(n for n in roots if n["storage"]<=spectator["storage"]<n["end_storage"])
    assert any(n.get("cast")==65 for n in listen.walk(statement))
    assert data.find("int(SeatInfos[PlayerSeatIndexes[LocalPlayerSeatIndex]].bAlwaysObserver)".encode("utf-16-le"))>=0
    # Independent UI override code recovered from the LZO-compressed package.
    # Offsets are coordinates in the private concatenated chunks, not published
    # package export offsets. Header/length are validated before decoding.
    private=listen.PROJECT_SANDBOX/"TGameGfxUI-allchunks.private"
    ui=PackageView(private)
    off=0x7796b9
    mem,size=struct.unpack_from("<II",ui.data,off+40)
    assert (mem,size)==(1965,1369)
    assert struct.unpack_from("<II",ui.data,off+4)==(ui.names.index("None"),0)
    decoder=Decoder(ui.data[off+48:off+48+size],ui)
    decoder.decode(mem)
    calls=[n["function"]["name"] for n in decoder.nodes if "function"in n]
    forbidden={"StartStandaloneGame","ConsoleCommand","ClientTravel","ServerTravel","Open"}
    assert not forbidden.intersection(calls)
    assert "SetPlayerInMatch" in calls
    assert not any(n.get("object",{}).get("name")=="NetMode" for n in decoder.nodes)
    report.update(at_utc=datetime.now(timezone.utc).isoformat(),runner="core/test_local_host_candidate.py",
                  guard_cases_checked=comparisons,passed=True,
                  native_semantics_crosscheck={"integer_or":158,"bool_to_int":65,
                                               "source_and_actual_bytecode_matched":True},
                  ui_override={"class_function":"TGGfxUISceneClient.StartMatch",
                               "private_decode_offset":off,"stored_script_bytes":size,"vm_bytes":mem,
                               "complete_decode_and_jumps_verified":True,"calls":calls,
                               "travel_or_standalone_call_found":False,"netmode_access_found":False},
                  source_unchanged=listen.sha(package.path.read_bytes())==listen.SOURCE_SHA256)
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package",type=Path)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    report=verify(PackageView(args.package))
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({"passed":report["passed"],"guard_cases_checked":report["guard_cases_checked"],
                      "candidate_sha256":report["candidate_sha256"],"ui_override_verified":True}))
