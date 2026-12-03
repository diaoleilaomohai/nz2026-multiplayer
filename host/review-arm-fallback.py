"""Independently reconstruct the fixed arm fallback artifact from state probes."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"core"))
from inspect_local_travel import PackageView
from ue3_script import Decoder


def children(node):
    return [child for child in node.get("children",[]) if child["opcode"]!=0x16]


def evaluate(node, mode, local, demo):
    op=node["opcode"]
    args=children(node)
    if op==0x24:
        return node["value"]
    if op==1:
        assert node["object"]["name"]=="NetMode"
        return mode
    if op==0x19:
        return evaluate(args[-1],mode,local,demo)
    if op==0x38:
        assert node["cast"]==58
        return int(evaluate(args[0],mode,local,demo))
    if node.get("function",{}).get("name")=="IsLocalPlayerPRI":
        return local
    if node.get("function",{}).get("name")=="IsPlayingDemo":
        return demo
    if node.get("native")==154:
        return evaluate(args[0],mode,local,demo)==evaluate(args[1],mode,local,demo)
    if node.get("native")==158:
        return evaluate(args[0],mode,local,demo)|evaluate(args[1],mode,local,demo)
    raise ValueError(node)


def main():
    base=PackageView(ROOT/"sandbox/object-state-probes-v1/UTGame.object-state.u")
    candidate=PackageView(ROOT/"sandbox/arm-fallback-candidate-v1/UTGame.arm-fallback.u")
    sha=lambda data:hashlib.sha256(data).hexdigest()
    assert sha(base.data)=="b18d0d6b85cffc3d04aa8fd1a577094daee9ae5f272f3a710c718938bcb59e17"
    assert sha(candidate.data)=="7c6cac68a70dc5d28cc14eaff59dbd47e49954e8dfd9cb51b8fd30ea06974d57"
    f=base.function("TGGameReplicationInfo.ProcessCharacterCreation")
    current=candidate.function(f["qualified"])
    old_d=Decoder(f["script"],base);old=old_d.decode(f["script_memory_size"])
    new_d=Decoder(current["script"],candidate);new=new_d.decode(current["script_memory_size"])
    guard=next(n for n in old if n["memory"]==6829)
    old_left=guard["children"][0]["children"][0]
    assert (old_left["storage"],old_left["end_storage"],old_left["memory"],old_left["end_memory"])==(4997,5017,6833,6865)
    assert f["script"][3515:3519]==b"\x0b"*4
    assert not any(4899<=n.get("target",-1)<4903 for n in old_d.nodes)
    expected=bytearray(f["script"][:3515]+f["script"][3519:4997]+b"\x9e"+f["script"][4997:5017]+b"\x24\x02\x16"+f["script"][5017:])
    assert expected[5019:5021]==b"\x24\x00"
    expected[5020]=2
    relocations=[]
    for node in old_d.nodes:
        if "target"not in node:
            continue
        location=node["storage"]-(4 if 3519<=node["storage"]<4997 else 0)
        target=node["target"]-(4 if 4903<=node["target"]<6833 else 0)
        struct.pack_into("<H",expected,location+1,target)
        if target!=node["target"]:
            relocations.append(dict(old_vm=node["memory"],old_target=node["target"],new_target=target))
    assert bytes(expected)==current["script"]
    all_expected=bytearray(base.data)
    all_expected[f["script_offset"]:f["script_offset"]+len(expected)]=expected
    assert bytes(all_expected)==candidate.data and len(candidate.data)==len(base.data)
    assert current["script_memory_size"]==f["script_memory_size"]==6937
    assert current["script_storage_size"]==f["script_storage_size"]==5069
    by_vm={n["memory"]:n for n in new}
    cases=0
    for mode in range(256):
        for local in (False,True):
            for demo in (False,True):
                vm=6788
                for _ in range(8):
                    if vm in(4926,4974):
                        break
                    node=by_vm[vm]
                    if node["opcode"]==7:
                        vm=node["end_memory"]if evaluate(node["children"][0],mode,local,demo)else node["target"]
                    else:
                        assert node["opcode"]==6
                        vm=node["target"]
                assert vm==(4926 if demo or (mode in(0,2)and local)else 4974)
                cases+=1
    # All original nested function calls/arguments survive relocation; this
    # fixed-artifact comparison excludes coordinates only, not context skips.
    def semantic(node):
        return {k:([semantic(x)for x in v]if k=="children"else v)for k,v in node.items()
                if k not in("memory","end_memory","storage","end_storage")}
    assert [semantic(n)for n in old_d.nodes if"function"in n]==[semantic(n)for n in new_d.nodes if"function"in n]
    for node in new_d.nodes:
        if node["opcode"]in(0x12,0x19):
            expression=node["children"][1]
            assert node["skip"]==expression["end_memory"]-expression["memory"]
    for n in old:
        if n is guard or 3515<=n["storage"]<3519:
            continue
        delta=-4 if 3519<=n["storage"]<4997 else 0
        mapped=next(x for x in new if x["storage"]==n["storage"]+delta)
        before=semantic(n);after=semantic(mapped)
        if"target"in before:
            before["target"]-=4 if 4903<=before["target"]<6833 else 0
        assert before==after
    differences=sum(a!=b for a,b in zip(base.data,candidate.data))
    report=dict(project="COOP26",at_utc=datetime.now(timezone.utc).isoformat(),passed=True,
                level="Independent exact one-function resource fallback review; engine runtime pending",
                candidate_sha256=sha(candidate.data),base_state_sha256=sha(base.data),changed_bytes=differences,
                full_package_independent_reconstruction=True,script_bytes=5069,vm=6937,
                source_nop_storage=[3515,3519],new_mode_guard_vm=6825,unchanged_local_guard_vm=6870,
                native_route_cases=cases,jump_relocations=relocations,
                guards="Only native NM0 permission extends to NM0/NM2; current PRI.IsLocalPlayerPRI and demo behavior preserved. All byte modes tested, DS1/remote3 denied except existing demo route.",
                unchanged="Both earlier cache/replication readiness guards, local-PRI predicate, DynamicLoadObject ArmMeshName/SkeletalMesh arguments, original setter, watchdog, diagnostics, package headers/tables and all other functions are unchanged.",
                effect="A missing requested arm resource may use the existing engine DynamicLoadObject for local listen host. No forced mesh, Pawn, GRI, loading flag or ready state.",
                limitations=["Actual reachability of this fallback has not been observed. Earlier readiness gates remain and may prevent it.",
                             "An arm mesh or missing failure report alone does not establish playable PVE; retain one-owner runtime and actual HUD/scene/listener validation."],
                runtime_verified=False,two_client_pve_verified=False)
    (ROOT/"reports/arm-fallback-independent-review.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(dict(passed=True,sha256=sha(candidate.data),different_bytes=differences,route_cases=cases)))


if __name__=="__main__":
    main()
