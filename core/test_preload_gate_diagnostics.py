"""Validate bounded query snapshots, null contexts and unchanged resource flow."""
import argparse
from datetime import datetime,timezone
import itertools
import json
from pathlib import Path

import build_preload_gate_diagnostics as gates
import build_arm_fallback_candidate as arms
import build_listen_candidate as common
import build_zone_diagnostics as zone
from inspect_local_travel import PackageView
from ue3_script import Decoder
from test_zone_diagnostics import control_flow,semantic
from test_object_state_diagnostics import environment,evaluate as object_value


def evaluate(node,env,current=None):
    if node.get("function",{}).get("name")in ("IsReplicationInfoLoadCompleteByPRI","IsCacheTextureLoaded"):
        if current is None or current["kind"]!="TGGRI":
            raise AssertionError("Native query executed on null/wrong-class GRI")
        env["query_calls"].append(node["function"]["name"])
        # Native function argument evaluation uses the caller FFrame.Object,
        # not the callee context object. The existing proven report template
        # relies on the same rule for PC.WorldInfo.NetMode arguments.
        argument=evaluate(node["children"][0],env,None)
        assert argument is env["pc"]["properties"][-3265]
        return env["ready"]if node["function"]["name"]=="IsReplicationInfoLoadCompleteByPRI"else env["texture"]
    if node["opcode"]==0x19:
        obj=evaluate(node["children"][0],env,current)
        if obj is None:
            return {29724:False,29736:False,-3097:0,-3401:None}[node["property"]["index"]]
        return evaluate(node["children"][1],env,obj)
    if node["opcode"]==0x2e and node["object"]["index"]==29885:
        obj=evaluate(node["children"][0],env,current)
        return obj if obj is not None and obj["kind"]=="TGGRI"else None
    children=[c for c in node.get("children",[])if c["opcode"]!=0x16]
    if node["opcode"]==0x38:
        assert node["cast"]==65
        return int(evaluate(children[0],env,current))
    if node.get("native")==158:
        return evaluate(children[0],env,current)|evaluate(children[1],env,current)
    if node.get("native")==148:
        return evaluate(children[0],env,current)<<evaluate(children[1],env,current)
    return object_value(node,env,current)


def verify(package):
    output,report=gates.build(package);base,_=arms.build(package);allowed=set();cases=0
    f=package.function(zone.LOCAL_HELPER);start=f["script_offset"];size=f["script_storage_size"]
    allowed.update(range(start,start+size));d=Decoder(output[start:start+size],package);roots=d.decode(f["script_memory_size"])
    edges,reach,live=control_flow(roots)
    assert [n["opcode"]for n in roots if n["memory"]in live]==[0x07,0x19,0x04]
    guard=roots[0]
    returned=roots[2]
    assert guard["target"]==returned["memory"]
    assert guard["children"][0]["native"]==119
    assert guard["children"][0]["children"][0]["opcode"]==0x2e
    assert guard["children"][0]["children"][0]["object"]["index"]==39812
    assert all(n["memory"]not in live for n in roots if n["opcode"]==0x20)
    assert not any(n["opcode"]in (0x0f,0x14)for n in d.nodes)
    native=roots[1]["children"][1];args=native["children"][:3]
    query_calls=[n for n in d.nodes if n.get("function",{}).get("name")in ("IsReplicationInfoLoadCompleteByPRI","IsCacheTextureLoaded")]
    assert len(query_calls)==2
    assert semantic(query_calls[0]["children"][0])==semantic(query_calls[1]["children"][0])
    rejected_cases=0
    for ready,texture,gri_kind,world,pid,pri_kind in itertools.product((False,True),(False,True),("None","OtherGRI","TGGRI"),(False,True),(0,17,257),("None","OtherPRI","TGPRI")):
        env,_=environment("LocalPlayer",pri_kind,gri_kind,world,False,False,False,playerid=pid)
        env.update(ready=ready,texture=texture,query_calls=[])
        condition=evaluate(guard["children"][0],env)
        if pri_kind!="TGPRI":
            assert condition is False
            assert guard["target"]==returned["memory"]
            # No report arguments are evaluated on this real CFG path. In
            # particular native(None) is never mocked as a false getter.
            rejected_cases+=1
            assert env["query_calls"]==[]
            continue
        assert condition is True
        observed=[evaluate(n,env)for n in args]
        expected=int(ready)|(int(texture)<<1)if world and gri_kind=="TGGRI"else 0
        assert observed==[pid,-239,expected]
        assert len(env["query_calls"])==(2 if world and gri_kind=="TGGRI"else 0)
        cases+=1
    for node in d.nodes:
        if node["opcode"]in (0x12,0x19):
            expr=node["children"][1]
            assert node["skip"]==expr["end_memory"]-expr["memory"]
    changes={c["script_offset"]:c for c in report["changes"]}
    for f in package.function_variants("TGPlayerController.PostBeginPlay"):
        start=f["script_offset"];change=changes[start];lo,hi=change["mutation_storage"]
        allowed.update(range(start+lo,start+hi))
        assert output[start+lo:start+hi]==b"\x0b"*10
        Decoder(output[start:start+f["script_storage_size"]],package).decode(f["script_memory_size"])
    f=package.function(gates.START);start=f["script_offset"];size=f["script_storage_size"]
    allowed.update(range(start,start+size));old_d=gates.IteratorDecoder(base[start:start+size],package);old=old_d.decode(f["script_memory_size"])
    new_d=gates.IteratorDecoder(output[start:start+size],package);new=new_d.decode(f["script_memory_size"])
    removed=[n for n in old if n["memory"]in (237,478)]
    assert len(removed)==2 and all(n.get("native")==231 for n in removed)
    original_async=next(n for n in old if n.get("function",{}).get("name")=="AsyncPreLoadReplicationInfo")
    new_async=next(n for n in new if n.get("function",{}).get("name")=="AsyncPreLoadReplicationInfo")
    added=next(n for n in new if n["storage"]==new_async["end_storage"])
    assert added["opcode"]==0x19
    cast=added["children"][0]
    assert cast["opcode"]==0x2e and cast["object"]["index"]==16045
    owner=cast["children"][0]
    assert owner["children"][0]["object"]["index"]==29756
    assert owner["children"][1]["object"]["index"]==-3229
    assert added["children"][1]["function"]["name"]=="ShowMoveStats"
    old_calls=[semantic(n)for n in old_d.nodes if "function"in n]
    new_calls=[semantic(n)for n in new_d.nodes if "function"in n and n["function"]["name"]!="ShowMoveStats"]
    assert old_calls==new_calls
    # Independently map original root/child coordinates through two deletions
    # and one insertion, with jump-to-Begin skipping the added diagnostic.
    record=changes[start];insert_size=record["inserted_storage"];insert_vm=record["inserted_vm"]
    storage_ranges=[(n["storage"],n["end_storage"])for n in removed]
    vm_ranges=[(n["memory"],n["end_memory"])for n in removed]
    def mapped(pos,ranges,insertion,extra):
        return pos-sum(hi-lo for lo,hi in ranges if hi<=pos)+(extra if pos>=insertion else 0)
    by_storage={n["storage"]:n for n in new}
    for node in old:
        if node in removed:
            continue
        current=by_storage[mapped(node["storage"],storage_ranges,original_async["end_storage"],insert_size)]
        assert semantic(current)==semantic(node)
        def descendants(a,b):
            # A root ending at the insertion point belongs before the added
            # diagnostic; its end coordinate excludes the insertion itself.
            for coordinate,ranges,insert_at,extra in (("storage",storage_ranges,original_async["end_storage"],insert_size),
                    ("end_storage",storage_ranges,original_async["end_storage"],insert_size),
                    ("memory",vm_ranges,original_async["end_memory"],insert_vm),
                    ("end_memory",vm_ranges,original_async["end_memory"],insert_vm)):
                expected=mapped(a[coordinate],ranges,insert_at,extra)
                if coordinate.startswith("end_")and a[coordinate]==insert_at and a["storage"]<original_async["end_storage"]:
                    expected-=extra
                assert b[coordinate]==expected,(coordinate,a[coordinate],b[coordinate],expected)
            for left,right in zip(a.get("children",[]),b.get("children",[])):
                descendants(left,right)
        descendants(node,current)
        if "target"in node:
            assert current["target"]==mapped(node["target"],vm_ranges,original_async["end_memory"],insert_vm)
        if "iterator_end"in node:
            assert current["iterator_end"]==mapped(node["iterator_end"],vm_ranges,original_async["end_memory"],insert_vm)
    for node in new_d.nodes:
        if node["opcode"]in (0x12,0x19):
            expr=node["children"][1]
            assert node["skip"]==expr["end_memory"]-expr["memory"]
    difference={i for i,(a,b)in enumerate(zip(base,output))if a!=b}
    assert difference and difference<=allowed and len(base)==len(output)
    report.update(passed=True,at_utc=datetime.now(timezone.utc).isoformat(),runner="core/test_preload_gate_diagnostics.py",
                  gate_null_class_identity_cases=cases,
                  missing_or_wrong_pri_paths_skip_all_queries_and_report=rejected_cases,
                  exact_four_physical_scripts_mutation_scope_verified=True,
                  all_existing_resource_calls_and_arguments_in_original_order=True,
                  all_original_root_child_coordinates_jumps_and_iterator_ends_verified=True,
                  helper_return_before_padding_and_full_context_skips_verified=True,
                  original_source_unchanged=common.sha(package.path.read_bytes())==common.SOURCE_SHA256)
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("package",type=Path)
    parser.add_argument("--output",type=Path,required=True);args=parser.parse_args()
    report=verify(PackageView(args.package));args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({"passed":True,"gate_cases":report["gate_null_class_identity_cases"],"candidate_sha256":report["candidate_sha256"]}))
