"""Independently inspect the fixed object-state candidate; no builder imports."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core"))
from inspect_local_travel import PackageView
from ue3_script import Decoder


def walk(node):
    yield node
    for child in node.get("children", []):
        yield from walk(child)


def parts(node):
    return [child for child in node.get("children", []) if child["opcode"] != 0x16]


def property_value(node, fields, current=None):
    op = node["opcode"]
    children = parts(node)
    if op in (0x24,0x1d):
        return node["value"]
    if op == 0x2a:
        return None
    if op == 1:
        return (fields if current is None else current[1])[node["object"]["index"]]
    if op == 0:
        return -233
    if op == 0x2d:
        return bool(property_value(children[0], fields, current))
    if op == 0x2e:
        value = property_value(children[0],fields,current)
        types = {-948: {"LocalPlayer"},27266: {"UTGRI","TGGRI"},39812: {"TGPRI"}}
        return value if value is not None and value[0] in types[node["object"]["index"]] else None
    if op == 0x19:
        owner = property_value(children[0],fields,current)
        if owner is None:
            # Explicit properties have independently checked serialized types.
            return {-3097:0,159602:"",27185:False,-3401:None,-804:0}[node["property"]["index"]]
        return property_value(children[1],fields,owner)
    if op == 0x38:
        value = property_value(children[0],fields,current)
        if node["cast"] in (58,65):
            return int(value)
        assert node["cast"] == 74
        try:
            return int(value)
        except ValueError:
            return 0
    native = node.get("native")
    left,right = [property_value(child,fields,current) for child in children]
    if native == 119:
        return left is not right
    if native == 148:
        return left << right
    if native == 158:
        return left | right
    raise AssertionError(node)


def main():
    base = PackageView(ROOT/"sandbox/host-ui-candidate-v1/UTGame.host-ui.u")
    candidate = PackageView(ROOT/"sandbox/object-state-probes-v1/UTGame.object-state.u")
    sha = lambda data: hashlib.sha256(data).hexdigest()
    assert sha(base.data) == "0baba026a48c8af157dd02ad2978dc2012fe8f82597bba79bec2439b0a64627c"
    assert sha(candidate.data) == "b18d0d6b85cffc3d04aa8fd1a577094daee9ae5f272f3a710c718938bcb59e17"
    allowed = set()
    helper_arguments = {}
    helper_evidence = []
    expected_context_types = {-3097:"IntProperty",159602:"StrProperty",27185:"BoolProperty",
                              -3401:"ObjectProperty",-804:"ByteProperty"}
    for index, expected in expected_context_types.items():
        actual = candidate.names[candidate.imports[-index-1][2]] if index < 0 else candidate.object_name(candidate.exports[index-1]["row"][0])
        assert actual == expected, (index,actual,expected)
    for name in ("SetLightEnvironment","ShowMoveStats"):
        f = candidate.function("TGPlayerController."+name)
        old = base.function(f["qualified"])
        assert (f["script_storage_size"],f["script_memory_size"]) == (old["script_storage_size"],old["script_memory_size"])
        allowed.update(range(f["script_offset"],f["script_offset"]+len(f["script"])))
        decoder=Decoder(f["script"],candidate)
        roots=decoder.decode(f["script_memory_size"])
        assert roots[0]["opcode"]==0x19 and roots[1]["opcode"]==4
        assert roots[1]["children"][0]["opcode"]==11 and roots[1]["storage"]==roots[0]["end_storage"]
        assert roots[-1]["opcode"]==0x53
        assert all(n["opcode"]==11 or (n["opcode"]==32 and n["object"]["index"]==0) for n in roots[2:-1])
        assert not any(n["opcode"]in (6,7,15,20,0x39,0x40,0x54) for n in decoder.nodes)
        for context in (n for n in decoder.nodes if n["opcode"] in (0x12,0x19)):
            expression=context["children"][1]
            assert context["skip"] == expression["end_memory"]-expression["memory"]
        native=roots[0]["children"][1]
        assert native["function"]["name"]=="TGOnlineClient.OnlinRequest_NtfRoleFigureActionReport"
        assert len(native["children"])==4 and native["children"][-1]["opcode"]==0x16
        original_d=Decoder(old["script"],base);old_roots=original_d.decode(old["script_memory_size"])
        assert roots[0]["children"][0]==old_roots[0]["children"][0]
        args=native["children"][:3]
        helper_arguments[name]=args
        if name=="ShowMoveStats":
            assert args[1].get("value")==-239
            assert args[0]["opcode"]==0x19 and args[0]["property"]["index"]==-3097
            assert args[0]["children"][0]["object"]["index"]==-3265
            value=args[2]
            def fields(node):
                if node.get("native")==158:
                    left,right=parts(node)
                    return fields(left)+[right]
                return [node]
            state_fields=fields(value)
            assert len(state_fields)==7
            for bit,node in enumerate(state_fields):
                if bit:
                    assert node["native"]==148 and parts(node)[1]["value"]==bit
            refs=sum("object"in n or ("function"in n and n["opcode"]==0x1c) for n in decoder.nodes)
            refs+=sum("property"in n for n in decoder.nodes)
            assert refs==26 and decoder.memory-len(f["script"])==104
            assert not any(n["opcode"]==32 for n in roots[2:-1]), "Unexpected reference padding"
        helper_evidence.append(dict(function=f["qualified"],storage=f["script_storage_size"],vm=f["script_memory_size"],
                                    immediate_void_return=True,all_context_skips_verified=True,
                                    report_only_reachable=True,no_added_state_assignment=True))
    # Null and type combinations use a separately assembled state model.
    checks=0
    for bits in range(128):
        state={-3345:("LocalPlayer",{}) if bits&2 else (("NetConnection",{})if bits&1 else None),
               -3262:("Pawn",{})if bits&4 else None,
               -3265:("TGPRI",{-3097:17,159602:"100001"})if bits&8 else None,
               -3235:("World",{-3401:("TGGRI",{27185:bool(bits&32)})if bits&16 else None,-804:2}),
               143772:bool(bits&64)}
        expected=bits | (1 if bits&2 else 0)
        if not bits&16:
            expected &= ~32
        actual=[property_value(n,state)for n in helper_arguments["ShowMoveStats"]]
        assert actual==[17 if bits&8 else 0,-239,expected]
        nm=[property_value(n,state)for n in helper_arguments["SetLightEnvironment"]]
        assert nm==[100001 if bits&8 else 0,-233,2]
        checks+=1
    for gri in (None,("OtherGRI",{})):
        state={-3345:None,-3262:None,-3265:("OtherPRI",{-3097:5}),-3235:("World",{-3401:gri,-804:2}),143772:False}
        assert property_value(helper_arguments["ShowMoveStats"][2],state)==(8+(16 if gri else 0))
        assert property_value(helper_arguments["SetLightEnvironment"][0],state)==0
        checks+=1
    state={-3345:None,-3262:None,-3265:None,-3235:None,143772:False}
    assert [property_value(n,state)for n in helper_arguments["ShowMoveStats"]]==[0,-239,0]
    assert [property_value(n,state)for n in helper_arguments["SetLightEnvironment"]]==[0,-233,0]
    checks+=1
    f=candidate.function("TGPlayerController.RealCharacterProcessingComplete")
    old=base.function(f["qualified"])
    old_d=Decoder(old["script"],base);old_roots=old_d.decode(old["script_memory_size"])
    new_d=Decoder(f["script"],candidate);roots=new_d.decode(f["script_memory_size"])
    phase=next(n for n in roots if n.get("function",{}).get("name")=="SetLightEnvironment")
    call=roots[roots.index(phase)+1]
    assert phase["children"][0]["value"]==-233 and call["function"]["name"]=="ShowMoveStats"
    lo,hi=call["storage"],call["end_storage"]
    assert hi-lo==10 and old["script"][lo:hi]==b"\x0b"*10
    assert f["script"][:lo]==old["script"][:lo] and f["script"][hi:]==old["script"][hi:]
    allowed.update(range(f["script_offset"]+lo,f["script_offset"]+hi))
    assignment=next(n for n in roots if n["opcode"]==0x14)
    assert assignment["children"][0]["children"][0]["object"]["index"]==143772
    assert assignment["children"][1]["opcode"]==0x27 and assignment["storage"]>hi
    differences={i for i,(a,b)in enumerate(zip(base.data,candidate.data))if a!=b}
    assert len(base.data)==len(candidate.data) and differences<=allowed
    # Actual existing OR/left-shift expression is cross-checked with its
    # embedded source so the mask decoder cannot silently mirror wrong natives.
    oldfn=base.function("TGOnlineClient.GetClientCustonRedBadgeBit")
    od=Decoder(oldfn["script"],base);od.decode(oldfn["script_memory_size"])
    assert any(n.get("native")==158 and any(c.get("native")==148 for c in parts(n)) for n in od.nodes)
    assert "flag = IN_FlagValue | (0x01<<int(IN_RedBadgeFlagType));".encode("utf-16-le") in base.data
    report=dict(project="COOP26",at_utc=datetime.now(timezone.utc).isoformat(),passed=True,
                level="Independent fixed-artifact controller state diagnostic review; runtime pending",
                candidate_sha256=sha(candidate.data),base_host_ui_sha256=sha(base.data),changed_bytes=len(differences),
                exact_three_script_mask=True,all_headers_tables_formals_and_other_bodies_unchanged=True,
                nullable_mask_independent_checks=checks,helpers=helper_evidence,
                late_phase=dict(nm_report_vm=phase["memory"],mask_vm=call["memory"],initial_true_assignment_vm=assignment["memory"],assignment_unchanged=True),
                native_semantic_crosscheck="Shipped GetClientCustonRedBadgeBit actualNative158/148 matches embedded OR/leftshift source. Cast74 is the existing working ParseOption-to-int path in InitGame.",
                safety="Object fields use full typed EX_Context; failed TGPRI/UTGRI casts are not dereferenced; first-player defaults false. Helpers execute report then immediate void Return, with no reachable literal fillers, Tick, timer or state write.",
                interpretation=["NM-stage item becomes TGPRI.Uin as int, absent/unparsable0; InitGame map540 positive control remains unchanged.",
                                "Mask key-239 item is PRI.PlayerID, not map or UIN. Adjacent same-self calls at the same site associate records only when identity is meaningful; zero identities cannot prove the same controller across phases.",
                                "PBP mask remains just before the real UI guard. Late mask follows-233 before the original bInitialProcessingComplete=true write; bit6false there is expected if not already set.",
                                "Dedicated one-owner scope remains mandatory; no functional initialization guards, Player/Pawn/PRI/GRI state, package length or config defaults change."],
                runtime_verified=False,two_client_pve_verified=False)
    (ROOT/"reports/object-state-independent-review.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(dict(passed=True,sha256=sha(candidate.data),changed_bytes=len(differences),state_checks=checks)))


if __name__=="__main__":
    main()
