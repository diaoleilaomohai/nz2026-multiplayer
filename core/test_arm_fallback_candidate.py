"""Check the narrow resource permission, real load path and whole-script scope."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path

import build_arm_fallback_candidate as arms
import build_listen_candidate as common
import build_object_state_diagnostics as states
from inspect_local_travel import PackageView
from ue3_script import Decoder
from test_zone_diagnostics import semantic,control_flow


def value(node,mode,local,demo):
    children=[n for n in node.get("children",[])if n["opcode"]!=0x16]
    if node["opcode"]==0x24:
        return node["value"]
    if node["opcode"]==0x01 and node["object"]["name"]=="NetMode":
        return mode
    if node["opcode"]==0x19:
        return value(children[-1],mode,local,demo)
    if node["opcode"]==0x38:
        assert node["cast"]==58
        return int(value(children[0],mode,local,demo))
    name=node.get("function",{}).get("name")
    if name=="IsLocalPlayerPRI":
        return local
    if name=="IsPlayingDemo":
        return demo
    if node.get("native")==154:
        return value(children[0],mode,local,demo)==value(children[1],mode,local,demo)
    if node.get("native")==158:
        return value(children[0],mode,local,demo)|value(children[1],mode,local,demo)
    raise AssertionError(node)


def verify(package):
    candidate,report=arms.build(package);base,_=states.build(package)
    f=package.function(arms.FUNCTION);start=f["script_offset"];size=f["script_storage_size"]
    before=Decoder(base[start:start+size],package);old=before.decode(f["script_memory_size"])
    after=Decoder(candidate[start:start+size],package);new=after.decode(f["script_memory_size"])
    old_guard=next(n for n in old if n["memory"]==6829)
    guard=next(n for n in new if n["memory"]==6825)
    local=next(n for n in new if n["memory"]==6870)
    demo_guard=next(n for n in new if n["memory"]==6788)
    assert semantic(local)==semantic(next(n for n in old if n["memory"]==6870))
    assert guard["target"]==local["target"]==4974
    comparison=guard["children"][0]
    assert comparison["native"]==154 and comparison["children"][0]["native"]==158
    modes=0;routes=0
    by_vm={n["memory"]:i for i,n in enumerate(new)}
    for mode in range(256):
        for is_local in (False,True):
            assert value(comparison,mode,is_local,False)==(mode in (0,2))
            modes+=1
            for demo in (False,True):
                pc=demo_guard["memory"]
                for _ in range(8):
                    if pc in (4926,4974):
                        break
                    node=new[by_vm[pc]]
                    if node["opcode"]==0x07:
                        pc=node["end_memory"]if value(node["children"][0],mode,is_local,demo)else node["target"]
                    else:
                        assert node["opcode"]==0x06
                        pc=node["target"]
                assert pc==(4926 if demo or mode in (0,2)and is_local else 4974)
                routes+=1
    load=next(n for n in new if n["memory"]==4926)
    dyn=next(n for n in common.walk(load)if n.get("function",{}).get("name")=="DynamicLoadObject")
    assert dyn["children"][0]["object"]["name"].endswith(".ArmMeshName")
    assert dyn["children"][1]["object"]["name"]=="SkeletalMesh"
    setter=next(n for n in after.nodes if n.get("function",{}).get("name")=="SetFirstPersonArmInfo")
    assert setter["memory"]>load["memory"]
    # Every original call and its full argument semantics stay intact; the
    # only added operation is integerOR in the installed fallback permission.
    assert [semantic(n)for n in before.nodes if "function"in n]==[semantic(n)for n in after.nodes if "function"in n]
    new_by_storage={n["storage"]:n for n in new}
    for node in old:
        if 3515<=node["storage"]<3519:
            assert node["opcode"]==0x0b
            continue
        if node is old_guard:
            continue
        delta=-4 if 3519<=node["storage"]<4997 else 0
        current=new_by_storage[node["storage"]+delta]
        assert semantic(current)==semantic(node)
        for coordinate in ("memory","end_memory","end_storage"):
            assert current[coordinate]==node[coordinate]+delta
        if "target"in node:
            expected=node["target"]-4 if 4903<=node["target"]<6833 else node["target"]
            assert current["target"]==expected
    for node in after.nodes:
        if node["opcode"]in (0x12,0x19):
            expression=node["children"][1]
            assert node["skip"]==expression["end_memory"]-expression["memory"]
    control_flow(new)
    difference={i for i,(a,b)in enumerate(zip(base,candidate))if a!=b}
    assert difference and difference<=set(range(start,start+size))and len(candidate)==len(base)
    # Both unchanged preload NM0 gates and original local predicate are proven
    # by AST equality above; no readiness flag assignment or timer is added.
    report.update(passed=True,at_utc=datetime.now(timezone.utc).isoformat(),
                  runner="core/test_arm_fallback_candidate.py",all_byte_netmode_local_cases=modes,
                  complete_demo_local_resource_route_cases=routes,
                  existing_dynamic_resource_and_setter_arguments_preserved=True,
                  every_other_root_ast_and_coordinates_relocated_exactly=True,
                  all_context_skips_and_jump_boundaries_verified=True,
                  exact_one_script_mutation_scope_verified=True,
                  all_other_package_bytes_headers_and_diagnostics_unchanged=True,
                  source_unchanged=common.sha(package.path.read_bytes())==common.SOURCE_SHA256)
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("package",type=Path)
    parser.add_argument("--output",type=Path,required=True);args=parser.parse_args()
    report=verify(PackageView(args.package));args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({"passed":True,"netmode_local_cases":report["all_byte_netmode_local_cases"],
                      "demo_local_route_cases":report["complete_demo_local_resource_route_cases"],
                      "candidate_sha256":report["candidate_sha256"]}))
