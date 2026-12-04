"""Fixed-artifact review of the guarded, bounded two-gate diagnostic."""
import argparse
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


class IteratorReader(Decoder):
    def expr(self):
        if self.data[self.position]!=47:
            return super().expr()
        node=dict(storage=self.position,memory=self.memory,opcode=self.number(1))
        self.nodes.append(node)
        node["children"]=[self.expr()]
        node["iterator_end"]=self.number(2)
        node.update(end_storage=self.position,end_memory=self.memory)
        return node


def walk(node):
    yield node
    for child in node.get("children",[]):
        yield from walk(child)


def semantic(node):
    return {key:([semantic(x)for x in value]if key=="children"else value)
            for key,value in node.items()if key not in("storage","end_storage","memory","end_memory")}


def validate_contexts(decoder):
    for node in decoder.nodes:
        if node["opcode"]in(18,25):
            expression=node["children"][1]
            assert node["skip"]==expression["end_memory"]-expression["memory"]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--candidate",type=Path,required=True)
    parser.add_argument("--sha256",required=True)
    args=parser.parse_args()
    base=PackageView(ROOT/"sandbox/arm-fallback-candidate-v1/UTGame.arm-fallback.u")
    candidate=PackageView(args.candidate)
    sha=lambda data:hashlib.sha256(data).hexdigest()
    assert sha(base.data)=="7c6cac68a70dc5d28cc14eaff59dbd47e49954e8dfd9cb51b8fd30ea06974d57"
    assert sha(candidate.data)==args.sha256.lower()
    expected=bytearray(base.data)
    evidence=[]
    # The helper's only reachable roots are valid-PRI test, authenticated
    # report, then void Return. Invalid PRI jumps over all native calls.
    f=candidate.function("TGPlayerController.ShowMoveStats")
    old=base.function(f["qualified"])
    decoder=Decoder(f["script"],candidate);roots=decoder.decode(f["script_memory_size"])
    assert (len(f["script"]),f["script_memory_size"])==(397,501)
    guard,report,returned=roots[:3]
    assert guard["opcode"]==7 and guard["target"]==returned["memory"]
    assert returned["opcode"]==4 and returned["children"][0]["opcode"]==11
    assert guard["end_storage"]==report["storage"] and report["end_storage"]==returned["storage"]
    condition=guard["children"][0]
    assert condition["native"]==119
    typed,none,eop=condition["children"]
    assert typed["opcode"]==46 and typed["object"]["index"]==39812
    assert typed["children"][0]["opcode"]==1 and typed["children"][0]["object"]["index"]==-3265
    assert none["opcode"]==42 and eop["opcode"]==22
    assert report["opcode"]==25 and roots[-1]["opcode"]==83
    old_decoder=Decoder(old["script"],base)
    old_helper_roots=old_decoder.decode(old["script_memory_size"])
    assert semantic(report["children"][0])==semantic(old_helper_roots[0]["children"][0])
    assert all(n["opcode"]==11 or(n["opcode"]==32 and n["object"]["index"]==0)for n in roots[3:-1])
    assert not any(n["opcode"]in(15,20,0x39,0x40,0x54)for n in decoder.nodes)
    validate_contexts(decoder)
    native=report["children"][1]
    assert native["function"]["name"]=="TGOnlineClient.OnlinRequest_NtfRoleFigureActionReport"
    item,key,value,eop=native["children"]
    assert item["opcode"]==25 and item["property"]["index"]==-3097
    assert item["children"][0]["object"]["index"]==-3265
    assert item["children"][1]["object"]["index"]==-3097
    assert key["value"]==-239 and eop["opcode"]==22
    assert value["native"]==158
    first,shift,_=value["children"]
    assert shift["native"]==148 and shift["children"][1]["value"]==1
    second=shift["children"][0]
    for term,name,index in ((first,"IsReplicationInfoLoadCompleteByPRI",29724),(second,"IsCacheTextureLoaded",29736)):
        assert term["opcode"]==56 and term["cast"]==65
        ctx=term["children"][0]
        assert ctx["opcode"]==25 and ctx["property"]["index"]==index
        typed_gri=ctx["children"][0]
        assert typed_gri["opcode"]==46 and typed_gri["object"]["index"]==29885
        gri=typed_gri["children"][0]
        assert gri["opcode"]==25 and gri["property"]["index"]==-3401
        assert [x["object"]["index"]for x in gri["children"]]==[-3235,-3401]
        call=ctx["children"][1]
        assert call["function"]["name"]==name
        assert call["children"][0]["opcode"]==1 and call["children"][0]["object"]["index"]==-3265
        assert len(call["children"])==2 and call["children"][1]["opcode"]==22
        assert candidate.object_name(candidate.exports[index-1]["row"][0])=="BoolProperty"
    # Independently spy guard decisions: no calls/report for None or wrong
    # class; valid zero-ID cases report real query bits, not a synthetic false.
    spy_cases=0
    for pri_kind in("None","OtherPRI","TGPRI"):
        for player_id in(0,257):
            for ready in(False,True):
                for texture in(False,True):
                    for gri_kind in("None","OtherGRI","TGGRI"):
                        pri=None if pri_kind=="None"else(pri_kind,{-3097:player_id})
                        gri=None if gri_kind=="None"else(gri_kind,{})
                        pc={-3265:pri,-3235:("World",{-3401:gri})}
                        calls=[]
                        def run(node,current=None):
                            op=node["opcode"]
                            descendants=[x for x in node.get("children",[])if x["opcode"]!=22]
                            if op in(0x24,0x1d):return node["value"]
                            if op==42:return None
                            if op==1:return(pc if current is None else current[1])[node["object"]["index"]]
                            if op==46:
                                obj=run(descendants[0],current)
                                kind={39812:"TGPRI",29885:"TGGRI"}[node["object"]["index"]]
                                return obj if obj is not None and obj[0]==kind else None
                            if op==25:
                                obj=run(descendants[0],current)
                                if obj is None:return{-3097:0,-3401:None,29724:False,29736:False}[node["property"]["index"]]
                                return run(descendants[1],obj)
                            if op==56:
                                assert node["cast"]==65
                                return int(run(descendants[0],current))
                            if node.get("function",{}).get("name")in("IsReplicationInfoLoadCompleteByPRI","IsCacheTextureLoaded"):
                                argument=run(descendants[0],None)
                                assert current is not None and current[0]=="TGGRI"
                                assert argument is not None and argument[0]=="TGPRI", "Native query received None or wrong PRI"
                                calls.append(node["function"]["name"])
                                return ready if calls[-1]=="IsReplicationInfoLoadCompleteByPRI"else texture
                            native_index=node.get("native")
                            if native_index==119:return run(descendants[0],current)is not run(descendants[1],current)
                            if native_index==158:return run(descendants[0],current)|run(descendants[1],current)
                            if native_index==148:return run(descendants[0],current)<<run(descendants[1],current)
                            raise AssertionError(node)
                        valid=bool(run(condition))
                        report_count=0
                        if valid:
                            assert run(item)==player_id
                            observed=run(value)
                            report_count+=1
                        else:
                            observed=None
                        query_count=len(calls)
                        if not valid:
                            assert guard["target"]==returned["memory"] and query_count==report_count==0
                        else:
                            assert report_count==1 and observed in range(4)
                            assert query_count==(2 if gri_kind=="TGGRI"else 0)
                            assert observed==((int(ready)|(int(texture)<<1))if gri_kind=="TGGRI"else 0)
                            if player_id==0:
                                assert report_count==1
                        spy_cases+=1
    refs=sum("object"in n or("function"in n and n["opcode"]==28)for n in decoder.nodes)
    refs+=sum("property"in n for n in decoder.nodes)
    assert decoder.memory-len(f["script"])==4*refs==104
    expected[f["script_offset"]:f["script_offset"]+len(f["script"])]=f["script"]
    evidence.append(dict(function=f["qualified"],valid_tgpri_guard=True,invalid_pri_direct_void_return=True,
                         reference_operands=refs,full_context_skips=True,valid_zero_id_reports=True))
    # Original PBP positions and behavior are identical except the early helper
    # invocation becomes ten inert root NOPs, avoiding premature query calls.
    for old in base.function_variants("TGPlayerController.PostBeginPlay"):
        d=Decoder(old["script"],base);r=d.decode(old["script_memory_size"])
        call=next(n for n in r if n.get("function",{}).get("name")=="ShowMoveStats")
        lo,hi=call["storage"],call["end_storage"]
        assert hi-lo==10 and call["end_memory"]==288
        expected[old["script_offset"]+lo:old["script_offset"]+hi]=b"\x0b"*10
        evidence.append(dict(function=old["qualified"],script_offset=old["script_offset"],early_call_removed=[lo,hi]))
    # Independently rebuild the exact StartProcessing two-log relocation.
    old=base.function("TGGameReplicationInfo.StartProcessingCharacterData")
    new=candidate.function(old["qualified"])
    old_d=IteratorReader(old["script"],base);old_roots=old_d.decode(old["script_memory_size"])
    new_d=IteratorReader(new["script"],candidate);new_roots=new_d.decode(new["script_memory_size"])
    assert old["script_storage_size"]==new["script_storage_size"]==737
    assert old["script_memory_size"]==new["script_memory_size"]==897
    asynchronous=next(n for n in new_roots if n.get("function",{}).get("name")=="AsyncPreLoadReplicationInfo")
    added=next(n for n in new_roots if n["storage"]==asynchronous["end_storage"])
    assert added["opcode"]==25 and added["children"][1]["function"]["name"]=="ShowMoveStats"
    typed_pc=added["children"][0]
    assert typed_pc["opcode"]==46 and typed_pc["object"]["index"]==16045
    owner=typed_pc["children"][0]
    assert owner["opcode"]==25 and owner["property"]["index"]==-3229
    assert owner["children"][0]["opcode"]==0 and owner["children"][0]["object"]["index"]==29756
    assert owner["children"][1]["object"]["index"]==-3229
    inserted=new["script"][added["storage"]:added["storage"]+278]
    assert added["end_storage"]-added["storage"]==41
    assert inserted[41:]==b"\x0b"*237
    rebuilt=bytearray(old["script"][:177]+old["script"][265:362]+old["script"][552:688]+inserted+old["script"][688:])
    def map_storage(position):
        return position-(88 if position>=265 else 0)-(190 if position>=552 else 0)+(278 if position>=688 else 0)
    def map_vm(position):
        return position-(92 if position>=329 else 0)-(206 if position>=684 else 0)+(298 if position>=840 else 0)
    for node in old_d.nodes:
        if 177<=node["storage"]<265 or 362<=node["storage"]<552:
            continue
        if"target"in node:
            struct.pack_into("<H",rebuilt,map_storage(node["storage"])+1,map_vm(node["target"]))
        if"iterator_end"in node:
            struct.pack_into("<H",rebuilt,map_storage(node["end_storage"]-2),map_vm(node["iterator_end"]))
    assert bytes(rebuilt)==new["script"]
    assert [semantic(n)for n in old_d.nodes if"function"in n]==[semantic(n)for n in new_d.nodes
            if"function"in n and n["function"]["name"]!="ShowMoveStats"]
    validate_contexts(new_d)
    boundaries={n["memory"]for n in new_roots}
    assert all(n["iterator_end"]in boundaries for n in new_d.nodes if"iterator_end"in n)
    expected[old["script_offset"]:old["script_offset"]+len(rebuilt)]=rebuilt
    assert bytes(expected)==candidate.data and len(base.data)==len(candidate.data)
    evidence.append(dict(function=old["qualified"],exact_independent_reconstruction=True,
                         original_resource_call_order_arguments_unchanged=True,
                         safe_owner_call_after_async_before_begin=True,iterator_ends_verified=True,
                         one_snapshot_per_qualifying_pri_per_original_invocation=True))
    report=dict(project="COOP26",at_utc=datetime.now(timezone.utc).isoformat(),passed=True,
                level="Independent guarded bounded preload diagnostic review; engine runtime pending",
                candidate_sha256=sha(candidate.data),base_arm_sha256=sha(base.data),
                changed_bytes=sum(a!=b for a,b in zip(base.data,candidate.data)),exact_four_scripts=True,
                whole_package_mask_verified=True,guard_spy_cases=spy_cases,functions=evidence,
                schema="key-239 itemPRI.PlayerID; bit0ReadyByPRI,bit1TextureCache. Values0..3 replace historical7bit object state. ValidPID0 is unassociated but still reports.",
                phase="Start snapshot uses TGPC(PRI.Owner) after existing Cache+Async and before Begin; late existing Show immediately follows-233. Existing PBP Show removed; NM and UIN probes preserved.",
                limitations=["Missing/wrong PRI returns without query/report. Missing/wrong PRI.Owner gives no early snapshot; absence cannot establish an unexecuted callsite or false readiness.",
                             "Same-PC.PRI consistency uses engine Owner association. Compare early/late only for meaningful matching identity; zero or mismatched identity is not the same controller.",
                             "Native getters already used by original code are reused; their internal behavior is unrecovered. Early false after Async is expected and is not itself a failure cause.",
                             "No native resource gate, watchdog, loading state, timer, helper, parameter or game object is added or forced."],
                runtime_verified=False,two_client_pve_verified=False)
    (ROOT/"reports/preload-gates-independent-review.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(dict(passed=True,sha256=sha(candidate.data),changed_bytes=report["changed_bytes"],guard_cases=spy_cases)))


if __name__=="__main__":
    main()
