"""Check same-PRI authorization, unchanged resource actions and complete relocation."""
import argparse
from datetime import datetime,timezone
import itertools
import json
from pathlib import Path

import build_listen_candidate as common
import build_local_material_candidate as candidate
import build_preload_gate_diagnostics as gates
from inspect_local_travel import PackageView
from ue3_script import Decoder


def semantic(node):
    return {k:([semantic(c)for c in value]if k=="children"else value)
            for k,value in node.items()if k not in
            ("storage","memory","end_storage","end_memory","target","skip")}


def evaluate(node,env,current=None):
    op=node["opcode"];children=[n for n in node.get("children",[])if n["opcode"]!=0x16]
    if "value"in node:return node["value"]
    if op==0x18:return evaluate(children[0],env,current)
    if op==0x38:
        assert node["cast"]==58
        return int(evaluate(children[0],env,current))
    if op==0x35:
        assert node["member"]["index"]==29654 and node["struct"]["index"]==29658
        index,array=children[0]["children"]
        assert index["object"]["index"]==29805 and array["object"]["index"]==29623
        return env["pri"]
    if op==0x01:
        name=node["object"]["name"]
        if name=="WorldInfo":return env["world"]
        if name=="NetMode":assert current is env["world"];return env["mode"]
        if name.endswith("bIsMMCityPlayer"):assert current is env["pri"];return env["city"]
        if name.endswith("bIsInternalDemoRecPlayer"):assert current is env["pri"];return env["demo"]
        raise AssertionError(node)
    if op==0x2d:return bool(evaluate(children[0],env,current))
    if op==0x19:
        obj=evaluate(children[0],env,current)
        return False if obj is None else evaluate(children[1],env,obj)
    name=node.get("function",{}).get("name")
    if name=="IsLocalPlayerPRI":
        assert current is env["pri"]
        env["locals"].append(current)
        return env["local"]
    if name in ("IsReplicationInfoLoadCompleteByPRI","IsCacheTextureLoaded"):
        argument=evaluate(children[0],env)
        assert argument is env["pri"]
        env["queries"].append((name,argument))
        return env["ready"]if name=="IsReplicationInfoLoadCompleteByPRI"else env["texture"]
    native=node.get("native")
    if native==154:return evaluate(children[0],env,current)==evaluate(children[1],env,current)
    if native==129:return not evaluate(children[0],env,current)
    if native==130:return bool(evaluate(children[0],env,current)and evaluate(children[1],env,current))
    if native==132:return bool(evaluate(children[0],env,current)or evaluate(children[1],env,current))
    raise AssertionError(node)


def verify(package):
    output,report=candidate.build(package);base,_=gates.build(package)
    f=package.function(candidate.FUNCTION);start=f["script_offset"];size=f["script_storage_size"]
    before=Decoder(base[start:start+size],package);old=before.decode(f["script_memory_size"])
    after=Decoder(output[start:start+size],package);new=after.decode(f["script_memory_size"])
    old_gate=next(n for n in old if n["memory"]==426);new_gate=next(n for n in new if n["memory"]==426)
    old_nm=next(n for n in before.nodes if n["memory"]==432)
    new_permission=next(n for n in after.nodes if n["memory"]==432)
    assert new_permission["native"]==132
    assert semantic(new_permission["children"][0])==semantic(old_nm)
    # The unchanged outer !MMCity, demo and ready/cache clauses are checked
    # after normalizing only the one NM expression to the original compare.
    def normalize(node):
        if node is new_permission:return semantic(old_nm)
        return {k:([normalize(c)for c in value]if k=="children"else value)
                for k,value in node.items()if k not in
                ("storage","memory","end_storage","end_memory","target","skip")}
    assert normalize(new_gate)==semantic(old_gate)
    cases=0;added=0
    for mode,local,city,demo,ready,texture in itertools.product(range(256),*(itertools.repeat((False,True),5))):
        pri=object();world=object()
        env=dict(pri=pri,world=world,mode=mode,local=local,city=city,demo=demo,
                 ready=ready,texture=texture,locals=[],queries=[])
        old_value=evaluate(old_gate["children"][0],env)
        expected_old=(mode==0 and not city)or demo or(ready and texture)
        assert old_value==expected_old
        env["locals"]=[];env["queries"]=[]
        value=evaluate(new_gate["children"][0],env)
        expected=((mode==0 or(mode==2 and local))and not city)or demo or(ready and texture)
        assert value==expected
        assert len(env["locals"])==(1 if mode==2 else 0)
        if value and not old_value:
            assert mode==2 and local and not city and not demo and not(ready and texture)
            added+=1
        cases+=1
    for mode in range(256):
        env=dict(pri=None,world=object(),mode=mode,local=True,city=False,demo=False,
                 ready=False,texture=False,locals=[],queries=[])
        assert evaluate(new_permission,env)==(mode==0)
        assert env["locals"]==[]
    log=next(n for n in old if n["storage"]==report["removed_log_storage"][0])
    # Removed expression contains only LogInternal, string concatenation,
    # casts, and reads. DynamicLoadObject is an earlier, retained statement.
    assert log["native"]==231
    assert not any("function"in n or n["opcode"]in (0x0f,0x14,0x39,0x40,0x46,0x54)
                   for n in common.walk(log))
    assert {n["native"]for n in common.walk(log)if "native"in n}<={231,168}
    old_calls=[semantic(n)for n in before.nodes if "function"in n]
    new_calls=[semantic(n)for n in after.nodes if "function"in n]
    # Only the additional same-PRI local test is new; all resource calls and
    # argument structures remain in their original execution order.
    expected_calls=list(old_calls)
    local_call=next(n for n in after.nodes if n.get("function",{}).get("name")=="IsLocalPlayerPRI"and n["memory"]<800)
    insertion=next(i for i,n in enumerate(before.nodes)if n.get("function",{}).get("name")=="IsReplicationInfoLoadCompleteByPRI")
    insertion=sum("function"in n for n in before.nodes[:insertion])
    expected_calls.insert(insertion,semantic(local_call))
    assert new_calls==expected_calls
    edits_storage=[(report["guard_storage"][0],report["guard_storage"][1],report["added_guard_storage"]),
                   (log["storage"],log["end_storage"],-report["added_guard_storage"])]
    edits_vm=[(report["guard_vm"][0],report["guard_vm"][1],report["added_guard_vm"]),
              (log["memory"],log["end_memory"],-report["added_guard_vm"])]
    def mapped(value,edits):return value+sum(delta for lo,hi,delta in edits if hi<=value)
    new_by_storage={n["storage"]:n for n in new}
    old_compare_id=id(old_nm)
    def coordinates(a,b):
        if id(a)==old_compare_id:return
        for key,edits in (("storage",edits_storage),("end_storage",edits_storage),("memory",edits_vm),("end_memory",edits_vm)):
            assert b[key]==mapped(a[key],edits),(key,a,b)
        if "target"in a:assert b["target"]==mapped(a["target"],edits_vm)
        for left,right in zip(a.get("children",[]),b.get("children",[])):coordinates(left,right)
    for node in old:
        if node is log:continue
        current=new_by_storage[mapped(node["storage"],edits_storage)]
        if node is old_gate:assert normalize(current)==semantic(node)
        else:assert semantic(current)==semantic(node)
        coordinates(node,current)
    lo=mapped(log["storage"],edits_storage)
    assert output[start+lo:start+lo+report["pure_nops"]]==b"\x0b"*report["pure_nops"]
    for n in after.nodes:
        if n["opcode"]in(0x12,0x19):
            e=n["children"][1];assert n["skip"]==e["end_memory"]-e["memory"]
        if n["opcode"]==0x18:
            e=n["children"][0];assert n["skip"]==e["end_memory"]-e["memory"]+1
    old_legacy=next(n for n in old if n["memory"]==1573)
    new_legacy=new_by_storage[mapped(old_legacy["storage"],edits_storage)]
    assert semantic(old_legacy)==semantic(new_legacy)
    old_refs=(before.memory-len(before.data))//4;new_refs=(after.memory-len(after.data))//4
    assert old_refs==new_refs and len(output)==len(base)
    diff={i for i,(left,right)in enumerate(zip(base,output))if left!=right}
    assert diff and all(start<=i<start+size for i in diff)
    report.update(passed=True,at_utc=datetime.now(timezone.utc).isoformat(),runner="core/test_local_material_candidate.py",
        permission_truth_cases=cases,newly_permitted_cases=added,null_pri_permission_cases=256,
        old_and_new_reference_operands=old_refs,all_resource_calls_arguments_order_preserved=True,
        all_original_ast_coordinates_jumps_and_context_spans_verified=True,
        exact_one_physical_body_package_mask_verified=True,removed_log_has_no_nonlog_calls_or_writes=True,
        legacy_branch_ast_unchanged=True,original_source_unchanged=common.sha(package.path.read_bytes())==common.SOURCE_SHA256)
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("package",type=Path)
    parser.add_argument("--output",type=Path,required=True);args=parser.parse_args()
    report=verify(PackageView(args.package));args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({"passed":True,"permission_cases":report["permission_truth_cases"],"candidate_sha256":report["candidate_sha256"]}))
