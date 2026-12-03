"""Expose selected existing initialization logs without changing game flow.

The original exact-hash package is read only. Optional --listen includes the
reviewed v2 listen candidate. Outputs and rollback remain private in sandbox.
There is no loading-screen bypass, fake state, memory injection or NetMode edit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import build_listen_candidate as listen
from inspect_local_travel import PackageView
from ue3_script import Decoder


SELECTED={
    "TGPlayerController.PostBeginPlay":["[meixuanfu Loading] PlayerController PostBeginPlay "],
    "TGGame.PostLogin":["TGGame::PostLogin(), GameSettings.Flags=", "[DirectConnectDS] NewPlayer=",
                        "TGPlayerController none, ClientLoadPlayerCharacter failed",
                        "PostLogin::ServerState="],
    "TGPlayerController.ServerLoadPlayerCharacter":["OnlineDS.QueryPlayerInfo(",
                                                   "[jerryjyguan] ServerLoadPlayerCharacter BSourceZoneIp:"],
    "TGPlayerController.CharacterProcessingComplete":["[meiuxanfu Loading] CharacterProcessingComplete set timer"],
    "TGPlayerController.RealCharacterProcessingComplete":["lokey RealCharacterProcessingComplete set bInitialProcessingComplete true"],
}


def build(original,include_listen=False):
    if listen.sha(original.data)!=listen.SOURCE_SHA256:
        raise ValueError("Only the exact reviewed original UTGame.u is accepted")
    if include_listen:
        data,base_report=listen.build(original)
        base_label="reviewed listen v2"
    else:
        data=original.data
        base_report={}
        base_label="original standalone behavior"
    # Parse the generated base in memory without writing an intermediate .u.
    base=original
    output=bytearray(data)
    changes=[]
    seen=set()
    expected_total=0
    for qualified,prefixes in SELECTED.items():
        for function in base.function_variants(qualified):
            if function["script_offset"] in seen:
                continue  # Two export records can point to the same script.
            seen.add(function["script_offset"])
            start=function["script_offset"]
            script=bytes(output[start:start+len(function["script"])])
            decoder=Decoder(script,base)
            roots=decoder.decode(function["script_memory_size"])
            found=[]
            for node in decoder.nodes:
                if node.get("native")!=231:
                    continue
                args=node.get("children",[])
                texts=[n["value"] for n in decoder.nodes if n["opcode"]==31
                       and node["storage"]<=n["storage"]<node["end_storage"]]
                matches=[prefix for prefix in prefixes if prefix in texts]
                if not matches:
                    continue
                if len(matches)!=1 or len(args)!=3 or args[1]["opcode"]!=0x4a or args[2]["opcode"]!=0x16:
                    raise ValueError("Selected LogInternal does not have one message and an empty optional tag")
                # Current-package native 231 has message + omitted tag + EOP.
                # Existing NZDIFF native 232 has one message + EOP. Retain the
                # whole original message expression, terminate one byte sooner,
                # and turn the old EOP into a root NOP. All later VM/storage
                # positions, jumps and total script sizes are identical.
                positions=[node["storage"],args[1]["storage"],args[2]["storage"]]
                expected=[231,0x4a,0x16]
                if [script[i] for i in positions]!=expected:
                    raise ValueError("Selected log call bytes differ from the reviewed parameter shape")
                for offset,value in zip(positions,(232,0x16,0x0b)):
                    output[start+offset]=value
                found.append(matches[0])
                changes.append({"function":qualified,"serial_offset":function["serial_offset"],
                                "script_offset":start,"script_storage_offsets":positions,
                                "old_bytes":expected,"new_bytes":[232,0x16,0x0b],
                                "message_prefix":matches[0],"message_expression_unchanged":True})
            if sorted(found)!=sorted(prefixes):
                raise ValueError(f"Selected existing log calls were not all found in {qualified}")
            expected_total+=len(prefixes)
            candidate=bytes(output[start:start+len(script)])
            after=Decoder(candidate,base)
            after_roots=after.decode(function["script_memory_size"])
            # Every existing root outside the converted logs remains at the
            # same VM/storage position. No other native calls are converted.
            protected=[(n["storage"],n["memory"],n["opcode"],n.get("target")) for n in roots
                       if not any(n["storage"]==c["script_storage_offsets"][0]
                                  for c in changes if c["script_offset"]==start)]
            actual={(n["storage"],n["memory"],n["opcode"],n.get("target")) for n in after_roots}
            if any(n not in actual for n in protected):
                raise ValueError("An unrelated root instruction or jump changed")
            for change in [c for c in changes if c["script_offset"]==start]:
                old=next(n for n in decoder.nodes if n["storage"]==change["script_storage_offsets"][0])
                new=next(n for n in after.nodes if n["storage"]==old["storage"])
                if old["children"][0]!=new["children"][0] or len(new["children"])!=2:
                    raise ValueError("A diagnostic altered its message expression or parameter count")
    if len(changes)!=expected_total or not changes:
        raise ValueError("Unexpected diagnostic site count")
    differences=[i for i,(a,b) in enumerate(zip(data,output)) if a!=b]
    allowed={c["script_offset"]+i for c in changes for i in c["script_storage_offsets"]}
    if set(differences)!=allowed or len(output)!=len(data):
        raise ValueError("Diagnostics changed bytes outside the exact selected calls")
    # Independently verify native 232's one-argument shape in both existing
    # room travel variants, rather than assuming an arbitrary log opcode swap.
    for function in original.function_variants(listen.TRAVEL):
        decoder=Decoder(function["script"],original)
        decoder.decode(function["script_memory_size"])
        warning=next(n for n in decoder.nodes if n.get("native")==232)
        if len(warning["children"])!=2 or warning["children"][-1]["opcode"]!=0x16:
            raise ValueError("Existing NZDIFF WarnInternal signature differs")
    report={"project":"COOP26","level":"Static selected-log diagnostics; no engine/loading success claim",
            "original_sha256":listen.SOURCE_SHA256,"base":base_label,"base_sha256":listen.sha(data),
            "candidate_sha256":listen.sha(output),"bytes":len(output),
            "selected_call_sites":len(changes),"different_bytes_from_base":len(differences),
            "existing_message_expressions_unchanged":True,"all_function_vm_sizes_unchanged":True,
            "all_absolute_jump_targets_verified":True,"all_package_tables_unchanged":True,
            "loading_or_gameplay_state_changed":False,"listen_v2_included":include_listen,
            "changes":changes,"native_world_verified":False,"two_client_pve_verified":False,
            "limitations":["WarnInternal visibility in this shipping engine remains a runtime observation.",
                           "Absent diagnostic text alone does not prove that its function never executed.",
                           "No loading gate, Pawn, GRI, NetMode or player authorization is forced."]}
    return bytes(output),report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package",type=Path)
    parser.add_argument("--listen",action="store_true")
    parser.add_argument("--output-dir",type=Path,required=True)
    args=parser.parse_args()
    package=PackageView(args.package)
    candidate,report=build(package,args.listen)
    directory=args.output_dir.resolve()
    if not directory.is_relative_to(listen.PROJECT_SANDBOX.resolve()) or directory.exists():
        raise ValueError("Use a fresh private project sandbox output directory")
    directory.mkdir(parents=True)
    original=directory/"UTGame.original.u"
    target=directory/"UTGame.diagnostic.u"
    original.write_bytes(package.data)
    target.write_bytes(candidate)
    if listen.sha(target.read_bytes())!=report["candidate_sha256"]:
        raise ValueError("Diagnostic candidate read-back hash differs")
    report.update(candidate_private=str(target),rollback_private=str(original),
                  rollback_sha256=listen.SOURCE_SHA256)
    (directory/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({k:v for k,v in report.items() if k!="changes"},ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
