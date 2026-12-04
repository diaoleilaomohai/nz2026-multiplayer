"""Read queue presence and the PCC timer on the already-reviewed two phase sites."""
import argparse
import json
from pathlib import Path
import struct

import build_character_route_diagnostics as route
import build_listen_candidate as common
import build_object_state_diagnostics as objects
import build_zone_diagnostics as zone
from inspect_local_travel import PackageView
from ue3_script import Decoder

BASE_SHA256="22dbe984871165948d66f011d02f21ea70b10aa76e8e43e41b85365d5b52ede2"
BASE_PATH=common.PROJECT_SANDBOX/"character-route-probes-v1/UTGame.character-route.u"


def scheduler_mask(package):
    gri=objects.context(objects.inst(-3235),objects.inst(-3401),-3401,package)
    queue=objects.context(b"\x2e"+zone.ref(29885)+gri,zone.virtual("IsProcessingAvatarData",package),29699,package)
    name=b"\x21"+struct.pack("<II",package.names.index("ProcessCharacterCreation"),0)
    timer=objects.context(gri,zone.virtual("IsTimerActive",package,name+b"\x4a"),-225,package)
    return b"\x9e\x38\x41"+queue+b"\x94\x38\x41"+timer+b"\x24\x01\x16\x16"


def build(package,base_path=BASE_PATH):
    if common.sha(package.data)!=common.SOURCE_SHA256:raise ValueError("Original source hash differs")
    base=Path(base_path).read_bytes()
    if common.sha(base)!=BASE_SHA256 or len(base)!=len(package.data):raise ValueError("Expected exact reviewed22 base")
    f=package.function(zone.LOCAL_HELPER);start=f["script_offset"];size=f["script_storage_size"]
    script=base[start:start+size];decoder=Decoder(script,package);roots=decoder.decode(f["script_memory_size"])
    if [n["opcode"]for n in roots[:4]]!=[7,7,25,4]:raise ValueError("Expected original double guarded report")
    outer=roots[2];native=outer["children"][1];args=native["children"]
    if native["function"]["name"]!="TGOnlineClient.OnlinRequest_NtfRoleFigureActionReport":raise ValueError("Original channel differs")
    arguments=b"".join(script[n["storage"]:n["end_storage"]]for n in args[:2])+scheduler_mask(package)+b"\x16"
    prefix=bytearray(script[outer["storage"]:native["storage"]])
    struct.pack_into("<H",prefix,outer["children"][0]["end_storage"]-outer["storage"],9+objects.measured(arguments,package))
    report=bytes(prefix)+script[native["storage"]:args[0]["storage"]]+arguments
    guards=script[:outer["storage"]]
    target=outer["memory"]+objects.measured(report,package)
    code=bytearray(guards+report+b"\x04\x0b")
    for guard in roots[:2]:struct.pack_into("<H",code,guard["storage"]+1,target)
    interior=dict(f,script_storage_size=size-1,script_memory_size=f["script_memory_size"]-1)
    balanced,padding=zone.balanced(bytes(code),interior,package)
    if padding["unreachable_none_constants"]:raise ValueError("Expected all26 references used without reference padding")
    padding["return_before_padding"]=True
    patched=balanced+b"\x53";check=Decoder(patched,package);check.decode(f["script_memory_size"])
    output=bytearray(base);output[start:start+size]=patched
    return bytes(output),{"project":"COOP26","level":"Bounded post-Begin queue/PCC timer snapshots; engine pending",
        "source_sha256":common.SOURCE_SHA256,"base_route_sha256":BASE_SHA256,"candidate_sha256":common.sha(output),
        "bytes":len(output),"different_bytes_from_route":sum(a!=b for a,b in zip(base,output)),
        "function":f["qualified"],"script_offset":start,"storage":size,"vm":f["script_memory_size"],"padding":padding,
        "schema":{"key":-239,"item":"PC.PRI.PlayerID","bit0":"GRI.IsProcessingAvatarData(): AvatarCharStatus.Length>0",
            "bit1":"GRI.IsTimerActive('ProcessCharacterCreation', default self)",
            "values":"0 neither;1 queue only;2 timer only;3 both","prior_selector_local_schema":"Historical; no longer selector/local or ready/cache"},
        "guard":"Unchanged typed TGPRI and TGGRI entry guards; invalid context directly returns without queries/report",
        "raw_gri_context_safety":"The typed GRI entry guard dominates both PC.WorldInfo.GRI reads, and the queue query repeats the typed cast. No script writes occur before/between the two readonly queries. Native IsTimerActive internals are not reconstructed.",
        "queue_getter_evidence":{"function":"TGGameReplicationInfo.IsProcessingAvatarData","script_offset":"0x116ea50","storage":17,"vm":25,"behavior":"return AvatarCharStatus.Length > 0"},
        "timer_evidence":{"function_import":-1812,"function":"Actor.IsTimerActive","return_bool_import":-225,
            "arguments":"Existing FName ProcessCharacterCreation and EmptyParm for the original optional object default; contextual receiver is the checked actual GRI"},
        "phase":"Unchanged current Start snapshot after BeginProcess returns; existing late Show after-233. No PBP Show.",
        "only_one_helper_body_changed":True,"start_begin_pcc_and_functional_permissions_unchanged":True,
        "new_helpers_fields_timers_or_per_tick_probe":False,"strict_single_owner_required":True,
        "limits":["Queue means one or more GRI entries, not membership of this exact PC.PRI; only one owner is permitted in this experiment.",
            "Timer-active reports registration on the checked GRI; it does not prove the timer callback ran or a PCC branch executed.",
            "A post-Begin report proves return from invocation, not tail completion; early queuefalse/timerfalse must be interpreted against the original return branches.",
            "StartLoopPRI.Owner versus ownerPC.PRI consistency remains an engine assumption. Zero/mismatched identity cannot link phases.",
            "The inherited timer query is existing engine behavior. No protected memory reading or new native entry was introduced."],
        "native_world_verified":False,"two_client_pve_verified":False}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("package",type=Path)
    parser.add_argument("--base-package",type=Path,default=BASE_PATH);parser.add_argument("--output-dir",type=Path,required=True);args=parser.parse_args()
    output,report=build(PackageView(args.package),args.base_package);directory=args.output_dir.resolve()
    if not directory.is_relative_to(common.PROJECT_SANDBOX.resolve())or directory.exists():raise ValueError("Use a fresh private sandbox directory")
    directory.mkdir(parents=True);(directory/"UTGame.character-scheduler.u").write_bytes(output)
    if common.sha((directory/"UTGame.character-scheduler.u").read_bytes())!=report["candidate_sha256"]:raise ValueError("Artifact readback differs")
    (directory/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(report,ensure_ascii=False,indent=2))
