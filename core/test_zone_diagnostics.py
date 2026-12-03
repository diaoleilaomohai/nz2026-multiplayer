"""Validate private authenticated stage-probe bytecode and exact mutation scope."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path

import build_zone_diagnostics as probe
import build_local_host_candidate as host
import build_listen_candidate as common
from inspect_local_travel import PackageView
from ue3_script import Decoder


def control_flow(roots):
    by_vm={n["memory"]:n for n in roots}
    edges={}
    for index,node in enumerate(roots):
        following=roots[index+1]["memory"] if index+1<len(roots) else None
        if node["opcode"] in (0x04,0x53):
            targets=[]
        elif node["opcode"]==0x06:
            targets=[node["target"]]
        elif node["opcode"]==0x07:
            targets=[node["target"],following]
        else:
            targets=[following]
        edges[node["memory"]]={t for t in targets if t is not None}
        assert edges[node["memory"]]<=by_vm.keys()

    def reachable(start):
        seen=set()
        todo=[start]
        while todo:
            at=todo.pop()
            if at not in seen:
                seen.add(at)
                todo.extend(edges[at]-seen)
        return seen

    return edges,reachable,reachable(roots[0]["memory"])


def semantic(node):
    return {k:([semantic(c)for c in value]if k=="children"else value)
            for k,value in node.items()
            if k not in ("storage","memory","end_storage","end_memory","target")}


def evaluate(node,environment):
    op=node["opcode"]
    children=[n for n in node.get("children",[]) if n["opcode"]!=0x16]
    if op==0x1d:
        return node["value"]
    if op==0x00:
        return environment["key"]
    if op==0x01 and node["object"]["name"]=="NetMode":
        return environment["mode"]
    if op==0x19:
        return evaluate(children[-1],environment)
    if op==0x38:
        assert node["cast"] in (58,65)
        return int(evaluate(children[0],environment))
    if op==0x1b and node["function"]["name"]=="IsLocalPlayerController":
        return environment["local"]
    raise AssertionError(node)


def verify(package):
    candidate,report=probe.build(package)
    original_size=len(package.data)
    assert len(candidate)==original_size
    base,_=host.build(package)
    allowed=set()
    cases=0
    execution=[]
    for helper in report["helpers"]:
        function=package.function(helper["function"])
        start=function["script_offset"]
        size=function["script_storage_size"]
        allowed.update(range(start,start+size))
        decoder=Decoder(candidate[start:start+size],package)
        roots=decoder.decode(function["script_memory_size"])
        edges,reachable,live=control_flow(roots)
        outer=roots[0]
        assert outer["opcode"]==0x19
        assert outer["skip"]==outer["children"][1]["end_memory"]-outer["children"][1]["memory"]
        native=[n for n in decoder.nodes if n.get("function",{}).get("name")=="TGOnlineClient.OnlinRequest_NtfRoleFigureActionReport"]
        assert len(native)==1
        assert [n["opcode"]for n in roots if n["memory"]in live]==[0x19,0x04]
        returned=roots[1]
        assert returned["children"][0]["opcode"]==0x0b
        assert returned["storage"]==outer["end_storage"]
        assert function["script"][-3:]==b"\x04\x0b\x53"
        assert roots[-1]["opcode"]==0x53
        assert all(n["memory"]not in live for n in roots if n["opcode"]==0x20)
        for n in decoder.nodes:
            if n["opcode"] in (0x12,0x19):
                expression=n["children"][1]
                assert n["skip"]==expression["end_memory"]-expression["memory"]
        arguments=native[0]["children"][:3]
        assert len(native[0]["children"])==4
        assert native[0]["children"][-1]["opcode"]==0x16
        for mode in range(256):
            for local in (False,True):
                for key in (-230,-231,-232,-233):
                    values=[evaluate(n,dict(mode=mode,local=local,key=key))for n in arguments]
                    expected_key=key if helper["function"]==probe.MODE_HELPER else -239
                    expected_value=mode if helper["function"]==probe.MODE_HELPER else int(local)
                    assert values==[540,expected_key,expected_value]
                    assert -240<=values[1]<=-200
                    cases+=1
        assert all(n["opcode"] in (0x19,0x20,0x0b,0x04,0x53)for n in roots)
        execution.append({"function":helper["function"],"reachable_roots":[
            {"vm":n["memory"],"opcode":hex(n["opcode"])}for n in roots if n["memory"]in live],
            "unreachable_reference_padding":sum(n["opcode"]==0x20 for n in roots),
            "void_return_copied_from_original":True,"all_context_extents_verified":True})
    helper_names={probe.MODE_HELPER.split(".")[-1],probe.LOCAL_HELPER.split(".")[-1]}
    expected_stages=[]
    for site in report["sites"]:
        qualified=site["function"]
        function=next(f for f in package.function_variants(qualified)if f["script_offset"]==site["script_offset"])
        start=function["script_offset"]
        if "positive_control_key"in site:
            old=Decoder(base[start:start+function["script_storage_size"]],package)
            old.decode(function["script_memory_size"])
            position=next(n["storage"]+1 for n in old.nodes if n.get("value")==-221)
            allowed.update(range(start+position,start+position+4))
            current=Decoder(candidate[start:start+function["script_storage_size"]],package)
            current.decode(function["script_memory_size"])
            assert sum(n.get("value")==-229 for n in current.nodes)==1
            continue
        lo,hi=site["envelope_storage"]
        allowed.update(range(start+lo,start+hi))
        decoder=Decoder(candidate[start:start+function["script_storage_size"]],package)
        roots=decoder.decode(function["script_memory_size"])
        edges,reachable,live=control_flow(roots)
        calls=[n for n in decoder.nodes if n.get("function",{}).get("name")in helper_names
               and lo<=n["storage"]<hi]
        assert calls[0]["function"]["name"]=="SetLightEnvironment"
        assert calls[0]["children"][0]["value"]==site["stage_key"]
        expected_stages.append(site["stage_key"])
        assert calls[0]["memory"]in live
        assert all(calls[0]["memory"]not in reachable(successor)
                   for successor in edges[calls[0]["memory"]])
        assert all(n["memory"]not in live for n in roots
                   if lo<=n["storage"]<hi and n["opcode"]==0x20)
        if qualified.endswith("PostBeginPlay"):
            assert len(calls)==1
            movement=site["local_probe_movement"]
            a,c=movement["affected_storage"]
            allowed.update(range(start+a,start+c))
            moved=next(n for n in roots if n.get("function",{}).get("name")=="ShowMoveStats")
            assert moved["end_memory"]==movement["guard_memory"]==288
            assert moved["memory"]in live
            guard=next(n for n in roots if n["memory"]==moved["end_memory"])
            old=Decoder(base[start:start+function["script_storage_size"]],package)
            old_roots=old.decode(function["script_memory_size"])
            old_guard=next(n for n in old_roots if n["memory"]==288)
            assert semantic(guard)==semantic(old_guard)
            # Every original root and nested expression after the replaced log
            # retains its AST, with exactly the independently expected move.
            original=[n for n in old_roots if n["storage"]>=hi]
            current=[n for n in roots if n["storage"]>=hi-10 and n is not moved]
            assert len(original)==len(current)
            for before,after in zip(original,current):
                assert semantic(before)==semantic(after)
                delta=-10 if before["storage"]<c else 0
                expected_storage=before["storage"]+delta
                assert after["storage"]==expected_storage
                def check_children(left,right):
                    for coordinate in ("storage","end_storage","memory","end_memory"):
                        assert right[coordinate]==left[coordinate]+delta
                    for old_child,new_child in zip(left.get("children",[]),right.get("children",[])):
                        check_children(old_child,new_child)
                check_children(before,after)
                if "target"in before:
                    expected_target=before["target"]-10 if 25<=before["target"]<=288 else before["target"]
                    assert after["target"]==expected_target
            preceding=next(n for n in roots if n["end_memory"]==moved["memory"])
            assert preceding["opcode"]==0x07 and preceding["target"]>guard["memory"]
            assert 119==preceding["children"][0].get("native")
            # Source order proves Super is before the moved report; its own
            # body may change Player state, so entry LocalPC=0 cannot decide it.
            super_call=next(n for n in roots if n.get("function",{}).get("index")==-2508)
            assert super_call["end_memory"]<moved["memory"]
        else:
            assert len(calls)==1
        if qualified.endswith("ServerLoadPlayerCharacter"):
            assert roots[roots.index(calls[0])+1]["opcode"]==0x04
            assert roots[roots.index(calls[0])+1]["children"][0]["opcode"]==0x0b
            assert candidate[start+hi:start+hi+2]==base[start+hi:start+hi+2]==b"\x04\x0b"
        execution.append({"function":qualified,"script_offset":start,"stage_key":site["stage_key"],
                          "stage_root_reachable":True,"stage_not_in_cfg_cycle":True,
                          "no_added_reference_literal_is_reachable":True,
                          "local_probe_immediately_precedes_guard":qualified.endswith("PostBeginPlay")})
    difference={i for i,(a,b)in enumerate(zip(base,candidate))if a!=b}
    assert difference and difference<=allowed
    assert sorted(expected_stages)==[-233,-232,-231,-230,-230]
    assert common.sha(package.path.read_bytes())==common.SOURCE_SHA256
    report.update(at_utc=datetime.now(timezone.utc).isoformat(),runner="core/test_zone_diagnostics.py",
                  passed=True,argument_cases_checked=cases,
                  exactly_one_native_report_per_helper_invocation=True,
                  precise_script_difference_allowlist_verified=True,
                  execution_structure_review=execution,
                  all_added_reference_padding_unreachable=True,
                  pbp_local_probe_after_super_immediately_before_guard=True,
                  original_source_unchanged=True,
                  checks=["Both helper bodies retain exact original storage/VM sizes and valid absolute jumps",
                          "Every helper null-context skip equals complete nested expression VM extent; all native arguments terminate with EOP",
                          "Helper reachable CFG is report Context then copied void Return; every ObjectNone padding root is unreachable",
                          "Query failure probe duplicates the immediately following original void Return before reference padding without removing the original Return",
                          "4096 helper invocations evaluate item540, stage key[-240,-200], actual byte NetMode/LocalPC correctly",
                          "All five callsite variants and both known-working InitGame positive-control variants decode fully",
                          "Only selected script envelopes changed; all package/function headers, tables and other bytes match v3",
                          "Stage probes occur in one-shot functions, not tick/timer loops"])
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package",type=Path)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    report=verify(PackageView(args.package))
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({"passed":True,"argument_cases_checked":report["argument_cases_checked"],
                      "candidate_sha256":report["candidate_sha256"]}))
