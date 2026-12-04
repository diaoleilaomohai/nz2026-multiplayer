"""Check typed rejection, actual selector/local bits and exact Start call movement."""
import argparse
from datetime import datetime,timezone
import itertools
import json
from pathlib import Path

import build_character_route_diagnostics as route
import build_listen_candidate as common
import build_preload_gate_diagnostics as gates
import build_zone_diagnostics as zone
from inspect_local_travel import PackageView
from ue3_script import Decoder
from test_zone_diagnostics import control_flow,semantic


def evaluate(node,env,current=None):
    op=node["opcode"];children=[c for c in node.get("children",[])if c["opcode"]!=0x16]
    if "value"in node:return node["value"]
    if op==0x2a:return None
    if op==0x01:return(env["pc"]if current is None else current)["properties"][node["object"]["index"]]
    if op==0x2e:
        obj=evaluate(children[0],env,current)
        return obj if obj is not None and obj["kind"]=={39812:"TGPRI",29885:"TGGRI"}[node["object"]["index"]]else None
    if op==0x19:
        obj=evaluate(children[0],env,current)
        if obj is None:return 0 if node["property"]["index"]==-3097 else None if node["property"]["index"]==-3401 else False
        return evaluate(children[1],env,obj)
    if op==0x2d:return bool(evaluate(children[0],env,current))
    if op==0x38:assert node["cast"]==65;return int(evaluate(children[0],env,current))
    if node.get("function",{}).get("name")=="IsLocalPlayerPRI":
        assert current is env["pri"]and current["kind"]=="TGPRI"
        env["local_calls"].append(current)
        return env["local"]
    native=node.get("native")
    if native==119:return evaluate(children[0],env,current)is not evaluate(children[1],env,current)
    if native==148:return evaluate(children[0],env,current)<<evaluate(children[1],env,current)
    if native==158:return evaluate(children[0],env,current)|evaluate(children[1],env,current)
    raise AssertionError(node)


def verify(package,base_path):
    output,report=route.build(package,base_path);base=Path(base_path).read_bytes();allowed=set()
    f=package.function(zone.LOCAL_HELPER);start=f["script_offset"];size=f["script_storage_size"]
    allowed.update(range(start,start+size))
    d=Decoder(output[start:start+size],package);roots=d.decode(f["script_memory_size"])
    _,_,live=control_flow(roots)
    assert [n["opcode"]for n in roots if n["memory"]in live]==[7,7,25,4]
    assert roots[0]["target"]==roots[1]["target"]==roots[3]["memory"]
    assert roots[3]["children"][0]["opcode"]==0x0b
    assert not any(n["opcode"]in(0x0f,0x14)or(n["opcode"]==0x20 and n["object"]["index"]==0)for n in d.nodes)
    refs=sum("object"in n or("function"in n and n["opcode"]==0x1c)for n in d.nodes)+sum("property"in n for n in d.nodes)
    assert refs==26 and d.memory-len(d.data)==26*4
    native=roots[2]["children"][1];assert native["function"]["name"]=="TGOnlineClient.OnlinRequest_NtfRoleFigureActionReport"
    old_d=Decoder(base[start:start+size],package);old_roots=old_d.decode(f["script_memory_size"])
    old_report=next(n for n in old_roots if n["opcode"]==0x19)
    assert semantic(roots[2]["children"][0])==semantic(old_report["children"][0])
    assert semantic(native["children"][0])==semantic(old_report["children"][1]["children"][0])
    valid=rejects=0
    for pri_kind,gri_kind,world,pid,selector,local in itertools.product(("None","OtherPRI","TGPRI"),("None","OtherGRI","TGGRI"),(False,True),(0,17,257),(False,True),(False,True)):
        pri=None if pri_kind=="None"else dict(kind=pri_kind,properties={-3097:pid})
        gri=None if gri_kind=="None"else dict(kind=gri_kind,properties={29627:selector})
        wi=dict(kind="World",properties={-3401:gri})if world else None
        env=dict(pc=dict(kind="TGPC",properties={-3265:pri,-3235:wi}),pri=pri,local=local,local_calls=[])
        report_calls=[];position=0
        while position<4:
            node=roots[position]
            if node["opcode"]==7:
                position=position+1 if evaluate(node["children"][0],env)else 3
            elif node["opcode"]==0x19:
                report_calls.append([evaluate(n,env)for n in native["children"][:3]]);position+=1
            else:break
        expected_valid=pri_kind=="TGPRI"and gri_kind=="TGGRI"and world
        if expected_valid:
            assert report_calls==[[pid,-239,int(selector)|(int(local)<<1)]]
            assert env["local_calls"]==[pri];valid+=1
        else:
            assert report_calls==[]and env["local_calls"]==[];rejects+=1
    for node in d.nodes:
        if node["opcode"]in(0x12,0x19):
            expression=node["children"][1];assert node["skip"]==expression["end_memory"]-expression["memory"]
    f=package.function(gates.START);start=f["script_offset"];size=f["script_storage_size"]
    allowed.update(range(start,start+size))
    before=gates.IteratorDecoder(base[start:start+size],package);old=before.decode(f["script_memory_size"])
    after=gates.IteratorDecoder(output[start:start+size],package);new=after.decode(f["script_memory_size"])
    change=report["changes"][1];lo,hi=change["old_block_storage"];vm_lo,vm_hi=change["old_block_vm"]
    begin=next(n for n in old if n.get("function",{}).get("name")=="BeginProcessCharacterData")
    disk=begin["end_storage"]-begin["storage"];vm=begin["end_memory"]-begin["memory"]
    assert(disk,vm)==(16,20)
    def moved_start(value,low,high,end,amount):
        return value+amount if low<=value<high else value-(high-low)if high<=value<end else value
    def moved_end(value,node_start,low,high,end,amount):
        if low<=node_start<high:return value+amount
        if high<=node_start<end:return value-(high-low)
        return value
    new_by_storage={n["storage"]:n for n in new}
    def coordinates(a,b):
        for key,low,high,end,amount in (("storage",lo,hi,begin["end_storage"],disk),("memory",vm_lo,vm_hi,begin["end_memory"],vm)):
            assert b[key]==moved_start(a[key],low,high,end,amount)
            assert b["end_"+key]==moved_end(a["end_"+key],a[key],low,high,end,amount)
        if "target"in a:assert b["target"]==moved_start(a["target"],vm_lo,vm_hi,begin["end_memory"],vm)
        if "iterator_end"in a:assert b["iterator_end"]==a["iterator_end"]
        assert semantic(a)==semantic(b)
        for left,right in zip(a.get("children",[]),b.get("children",[])):coordinates(left,right)
    for node in old:
        current=new_by_storage[moved_start(node["storage"],lo,hi,begin["end_storage"],disk)]
        coordinates(node,current)
    old_calls=[semantic(n)for n in before.nodes if"function"in n and n["function"]["name"]!="ShowMoveStats"]
    new_calls=[semantic(n)for n in after.nodes if"function"in n and n["function"]["name"]!="ShowMoveStats"]
    assert old_calls==new_calls
    current_begin=next(n for n in new if n.get("function",{}).get("name")=="BeginProcessCharacterData")
    owner_call=next(n for n in new if n["storage"]==current_begin["end_storage"])
    assert owner_call["opcode"]==0x19 and owner_call["children"][1]["function"]["name"]=="ShowMoveStats"
    demo=next(n for n in new if n["memory"]==386)
    assert demo["target"]==current_begin["memory"]==542
    for node in after.nodes:
        if node["opcode"]in(0x12,0x19):
            expression=node["children"][1];assert node["skip"]==expression["end_memory"]-expression["memory"]
    diff={i for i,(left,right)in enumerate(zip(base,output))if left!=right}
    assert diff and diff<=allowed and len(base)==len(output)
    report.update(passed=True,at_utc=datetime.now(timezone.utc).isoformat(),runner="core/test_character_route_diagnostics.py",
        valid_selector_local_identity_cases=valid,missing_wrong_type_context_rejection_cases=rejects,
        total_execution_paths=valid+rejects,invalid_context_local_calls_and_reports=0,
        helper_reference_operands=26,helper_none_reference_padding=0,helper_live_roots=[7,7,25,4],
        exact_two_physical_body_mask=True,global_report_template_unchanged=True,
        all_start_root_child_coordinates_jumps_iterators_verified=True,original_resource_call_arguments_and_order_preserved=True,
        original_demo_branch_reaches_same_moved_begin=True,begin_function_bytes_unchanged=True,
        original_source_unchanged=common.sha(package.path.read_bytes())==common.SOURCE_SHA256)
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("package",type=Path)
    parser.add_argument("--base-package",type=Path,default=route.BASE_PATH);parser.add_argument("--output",type=Path,required=True);args=parser.parse_args()
    report=verify(PackageView(args.package),args.base_package);args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({"passed":True,"paths":report["total_execution_paths"],"candidate_sha256":report["candidate_sha256"]}))
