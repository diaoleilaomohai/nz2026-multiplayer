"""Independent AST, null-context, identity, reference-budget and mutation checks."""
import argparse
from datetime import datetime,timezone
import itertools
import json
from pathlib import Path

import build_object_state_diagnostics as state
import build_host_ui_candidate as host_ui
import build_listen_candidate as common
import build_zone_diagnostics as zone
from inspect_local_travel import PackageView
from ue3_script import Decoder
from test_zone_diagnostics import control_flow


def evaluate(node,environment,current=None):
    opcode=node["opcode"]
    children=[c for c in node.get("children",[])if c["opcode"]!=0x16]
    if opcode in (0x1d,0x24):
        return node["value"]
    if opcode==0x2a:
        return None
    if opcode==0x00:
        assert node["object"]["index"]==12519
        return environment["stage"]
    if opcode==0x01:
        return (environment["pc"]if current is None else current)["properties"][node["object"]["index"]]
    if opcode==0x2d:
        return bool(evaluate(children[0],environment,current))
    if opcode==0x38:
        operand=evaluate(children[0],environment,current)
        if node["cast"]in (58,65):
            return int(operand)
        assert node["cast"]==74
        try:
            return int(operand)
        except ValueError:
            return 0
    if opcode==0x2e:
        obj=evaluate(children[0],environment,current)
        if obj is None:
            return None
        index=node["object"]["index"]
        expected={-948:{"LocalPlayer"},39812:{"TGPRI"},27266:{"UTGRI","TGGRI"}}[index]
        return obj if obj["kind"]in expected else None
    if opcode==0x19:
        obj=evaluate(children[0],environment,current)
        if obj is None:
            # Independent UE3 Context contract: null skips the entire nested
            # expression and clears the declared property's result type.
            return {159602:"",-3097:0,27185:False,-3401:None,-804:0}[node["property"]["index"]]
        return evaluate(children[1],environment,obj)
    native=node.get("native")
    operands=[evaluate(c,environment,current)for c in children]
    if native==119:
        return operands[0]is not operands[1]
    if native==148:
        return operands[0]<<operands[1]
    if native==158:
        return operands[0]|operands[1]
    raise AssertionError(node)


def environment(player_kind,pri_kind,gri_kind,world,pawn,first,initial,uin="100001",playerid=17,mode=2,stage=-230):
    def obj(kind,properties=None):
        return dict(kind=kind,properties=properties or {})
    player=None if player_kind=="None"else obj(player_kind)
    pri=None if pri_kind=="None"else obj(pri_kind,{-3097:playerid,159602:uin})
    gri=None if gri_kind=="None"else obj(gri_kind,{27185:first})
    wi=obj("World",{-3401:gri,-804:mode})if world else None
    pc=obj("TGPC",{-3345:player,-3262:obj("Pawn")if pawn else None,-3265:pri,-3235:wi,143772:initial})
    expected_bits=(player is not None,player_kind=="LocalPlayer",pawn,pri is not None,
                   world and gri is not None,world and gri_kind in ("UTGRI","TGGRI")and first,initial)
    expected_mask=sum(int(flag)<<i for i,flag in enumerate(expected_bits))
    return dict(pc=pc,stage=stage),expected_mask


def verify(package):
    candidate,report=state.build(package)
    base,_=host_ui.build(package)
    allowed=set();arguments={};execution=[]
    for helper in report["helpers"]:
        f=package.function(helper["function"]);start=f["script_offset"];size=f["script_storage_size"]
        allowed.update(range(start,start+size))
        decoder=Decoder(candidate[start:start+size],package);roots=decoder.decode(f["script_memory_size"])
        edges,reach,live=control_flow(roots)
        assert [n["opcode"]for n in roots if n["memory"]in live]==[0x19,0x04]
        assert roots[1]["children"][0]["opcode"]==0x0b
        assert roots[-1]["opcode"]==0x53
        assert roots[1]["storage"]==roots[0]["end_storage"]
        assert all(n["memory"]not in live for n in roots if n["opcode"]==0x20)
        assert not any(n["opcode"]in (0x0f,0x14,0x39,0x40,0x46,0x54)for n in decoder.nodes)
        for node in decoder.nodes:
            if node["opcode"]in (0x12,0x19):
                expression=node["children"][1]
                assert node["skip"]==expression["end_memory"]-expression["memory"]
        native=roots[0]["children"][1]
        assert native["function"]["name"]=="TGOnlineClient.OnlinRequest_NtfRoleFigureActionReport"
        assert len(native["children"])==4 and native["children"][-1]["opcode"]==0x16
        arguments[helper["function"]]=native["children"][:3]
        # Count actual serialized UObject reference operands independently of
        # builder's fill budget. Show's26 references exactly match original.
        refs=sum("object"in n or "function"in n and n["opcode"]==0x1c for n in decoder.nodes)
        refs+=sum("property"in n for n in decoder.nodes)
        assert decoder.memory-len(decoder.data)==4*refs
        if helper["function"]==zone.LOCAL_HELPER:
            assert refs==26 and helper["padding"]["unreachable_none_constants"]==0
        execution.append({"function":helper["function"],"actual_object_reference_operands":refs,
                          "all_context_extents_verified":True,"reachable_roots":"Context report then void Return",
                          "no_writes_or_array_mutations":True,"all_reference_padding_unreachable":True})
    mask_args=arguments[zone.LOCAL_HELPER];mode_args=arguments[zone.MODE_HELPER]
    cases=0
    for values in itertools.product(("None","LocalPlayer","NetConnection","Player"),
                                     ("None","TGPRI","OtherPRI"),
                                     ("None","UTGRI","TGGRI","OtherGRI"),
                                     (False,True),(False,True),(False,True),(False,True)):
        env,mask=environment(*values)
        item,key,result=[evaluate(n,env)for n in mask_args]
        assert (item,key,result)==(0 if values[1]=="None"else 17,-239,mask)
        uin,stage,nm=[evaluate(n,env)for n in mode_args]
        assert (uin,stage,nm)==(100001 if values[1]=="TGPRI"else 0,-230,2 if values[3]else 0)
        assert 0<=result<128 and -240<=key<=-200
        cases+=1
    identity_cases=0
    for uin in ("100001","","not-a-number"):
        for playerid in (0,1,17,100001):
            for mode in range(256):
                for stage in (-230,-231,-232,-233):
                    env,mask=environment("LocalPlayer","TGPRI","TGGRI",True,True,True,False,uin,playerid,mode,stage)
                    assert [evaluate(n,env)for n in mode_args]==[100001 if uin=="100001"else 0,stage,mode]
                    assert [evaluate(n,env)for n in mask_args]==[playerid,-239,mask]
                    identity_cases+=1
    site=report["late_callsite"];f=package.function(site["function"]);start=f["script_offset"]
    lo,hi=site["mutation_storage"];allowed.update(range(start+lo,start+hi))
    before=Decoder(base[start:start+f["script_storage_size"]],package);old_roots=before.decode(f["script_memory_size"])
    after=Decoder(candidate[start:start+f["script_storage_size"]],package);roots=after.decode(f["script_memory_size"])
    added=next(n for n in roots if lo<=n["storage"]<hi and n.get("function",{}).get("name")=="ShowMoveStats")
    prior=roots[roots.index(added)-1]
    assert prior["function"]["name"]=="SetLightEnvironment"and prior["children"][0]["value"]==-233
    assert prior["end_storage"]==added["storage"]and added["end_storage"]==hi
    assert [n for n in roots if n["storage"]>=hi]==[n for n in old_roots if n["storage"]>=hi]
    assert [n for n in roots if n["storage"]<lo]==[n for n in old_roots if n["storage"]<lo]
    assignment=next(n for n in roots if n["opcode"]==0x14)
    assert assignment["storage"]>added["end_storage"]
    edges,reachable,live=control_flow(roots);assert added["memory"]in live
    assert all(added["memory"]not in reachable(next_vm)for next_vm in edges[added["memory"]])
    difference={i for i,(a,b)in enumerate(zip(base,candidate))if a!=b}
    assert difference and difference<=allowed and len(candidate)==len(base)
    # Native/cast semantics cross-check from independently existing code and
    # its source, rather than merely assigning the generator's token meaning.
    shift_source=package.function("TGOnlineClient.GetClientCustonRedBadgeBit")
    d=Decoder(shift_source["script"],package);existing=d.decode(shift_source["script_memory_size"])
    shift=existing[0]["children"][1]["children"][1]
    assert shift["native"]==148 and shift["children"][0]["opcode"]==0x26
    assert package.data.find("flag = IN_FlagValue | (0x01<<int(IN_RedBadgeFlagType));".encode("utf-16-le"))>=0
    init=package.function_variants("TGGame.InitGame")[-1]
    d=Decoder(init["script"],package);d.decode(init["script_memory_size"])
    original_string_to_int=next(n for n in d.nodes if n.get("cast")==74
        and any(c.get("function",{}).get("name")=="ParseOption"for c in n.get("children",[])))
    assert any(c.get("value")=="NZLocalRoom"for c in common.walk(original_string_to_int))
    report.update(passed=True,at_utc=datetime.now(timezone.utc).isoformat(),
                  runner="core/test_object_state_diagnostics.py",nullable_state_cases=cases,
                  byte_netmode_identity_cases=identity_cases,
                  independent_execution_structure=execution,
                  exact_three_script_mutation_allowlist_verified=True,
                  original_headers_tables_parameters_tails_and_other_bytes_unchanged=True,
                  original_initial_complete_assignment_untouched=True,
                  every_added_state_access_has_full_null_context=True,
                  native_semantics_crosscheck={"integer_shift":148,"string_to_int":74,
                      "shift_original_function":"TGOnlineClient.GetClientCustonRedBadgeBit",
                      "string_int_existing_positive_control":"TGGame.InitGame NZLocalRoom ParseOption cast"},
                  original_source_unchanged=common.sha(package.path.read_bytes())==common.SOURCE_SHA256)
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("package",type=Path)
    parser.add_argument("--output",type=Path,required=True);args=parser.parse_args()
    report=verify(PackageView(args.package))
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({"passed":True,"nullable_state_cases":report["nullable_state_cases"],
                      "byte_netmode_identity_cases":report["byte_netmode_identity_cases"],
                      "candidate_sha256":report["candidate_sha256"]}))
