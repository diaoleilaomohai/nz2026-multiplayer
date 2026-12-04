"""Independent fixed-artifact local listen material-route authorization review."""
from datetime import datetime, timezone
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"core"))
from inspect_local_travel import PackageView
from ue3_script import Decoder


def walk(n):
    yield n
    for c in n.get("children",[]):
        yield from walk(c)


def semantic(n):
    return {k:([semantic(x)for x in v]if k=="children"else v)for k,v in n.items()
            if k not in("storage","end_storage","memory","end_memory")}


def main():
    base=PackageView(ROOT/"sandbox/preload-gate-probes-v2/UTGame.preload-gates.u")
    candidate=PackageView(ROOT/"sandbox/local-material-candidate-v1/UTGame.local-material.u")
    sha=lambda x:hashlib.sha256(x).hexdigest()
    assert sha(base.data)=="a46178b484ed972605f10ef587a8b2e9bd1d257a610fe85c917a8f11123e0fb0"
    assert sha(candidate.data)=="722e4fcf49927bdda137a74b6420373ea70c8b0347422505877c3cbf80b7588f"
    old=base.function("TGGameReplicationInfo.ProcessCharacterCreation")
    new=candidate.function(old["qualified"])
    before=Decoder(old["script"],base);old_roots=before.decode(old["script_memory_size"])
    after=Decoder(new["script"],candidate);new_roots=after.decode(new["script_memory_size"])
    compare=next(n for n in before.nodes if n["memory"]==432)
    local_guard=next(n for n in old_roots if n["memory"]==6870)
    local_expr=local_guard["children"][0]
    assert local_expr["children"][0]["member"]["index"]==29654
    raw=old["script"][compare["storage"]:compare["end_storage"]]
    nm2=bytearray(raw)
    zero=compare["children"][1]["children"][0]
    assert nm2[zero["storage"]-compare["storage"]:zero["storage"]-compare["storage"]+2]==b"\x24\x00"
    nm2[zero["storage"]-compare["storage"]+1]=2
    local_bytes=old["script"][local_expr["storage"]:local_expr["end_storage"]]
    def full_skip(expr):
        d=Decoder(expr,base);d.decode()
        return b"\x18"+struct.pack("<H",d.memory+1)+expr
    added_and=b"\x82"+bytes(nm2)+full_skip(local_bytes)+b"\x16"
    expanded=b"\x84"+raw+full_skip(added_and)+b"\x16"
    old_disk=compare["end_storage"]-compare["storage"]
    old_vm=compare["end_memory"]-compare["memory"]
    d=Decoder(expanded,base);d.decode()
    add_disk=len(expanded)-old_disk
    add_vm=d.memory-old_vm
    assert (add_disk,add_vm)==(76,108)
    log=next(n for n in old_roots if n["memory"]==2722)
    assert log["native"]==231
    assert not any("function"in n for n in walk(log))
    assert all(n.get("native")in(168,231)for n in walk(log)if"native"in n)
    nops=log["end_storage"]-log["storage"]-add_disk
    assert nops==78
    lo,hi=compare["storage"],compare["end_storage"]
    loglo,loghi=log["storage"],log["end_storage"]
    patched=bytearray(old["script"][:lo]+expanded+old["script"][hi:loglo]+b"\x0b"*nops+old["script"][loghi:])
    def disk(position):
        assert not lo<position<hi and not loglo<position<loghi
        return position+(add_disk if position>=hi else 0)-(add_disk if position>=loghi else 0)
    def vm(position):
        assert not compare["memory"]<position<compare["end_memory"]
        assert not log["memory"]<position<log["end_memory"]
        return position+(add_vm if position>=compare["end_memory"]else 0)-(add_vm if position>=log["end_memory"]else 0)
    for n in before.nodes:
        if loglo<=n["storage"]<loghi:
            continue
        if"target"in n:
            struct.pack_into("<H",patched,disk(n["storage"])+1,vm(n["target"]))
    assert bytes(patched)==new["script"]
    whole=bytearray(base.data)
    whole[old["script_offset"]:old["script_offset"]+len(patched)]=patched
    assert bytes(whole)==candidate.data and len(base.data)==len(candidate.data)
    assert (new["script_memory_size"],new["script_storage_size"])==(old["script_memory_size"],old["script_storage_size"])
    guard=next(n for n in new_roots if n["memory"]==426)
    assert guard["opcode"]==7
    old_guard=next(n for n in old_roots if n["memory"]==426)
    old_legacy=next(n for n in old_roots if n["memory"]==1573)
    new_legacy=next(n for n in new_roots if n["memory"]==1681)
    assert semantic(old_legacy["children"][0])==semantic(new_legacy["children"][0])
    # Evaluate the actual transformed boolean AST and spy short-circuit calls.
    cases=0
    for mode,local,city,demo,ready,texture in itertools.product(range(256),(False,True),(False,True),(False,True),(False,True),(False,True)):
        calls=[]
        def evaluate(n):
            op=n["opcode"]
            c=[x for x in n.get("children",[])if x["opcode"]!=22]
            if op==36:return n["value"]
            if op==1:
                name=n["object"]["name"]
                if name=="NetMode":return mode
                if name.endswith("bIsMMCityPlayer"):return city
                if name.endswith("bIsInternalDemoRecPlayer"):return demo
                raise AssertionError(name)
            if op==45:return bool(evaluate(c[0]))
            if op in(24,56):return evaluate(c[0])
            if op==25:return evaluate(c[-1])
            name=n.get("function",{}).get("name")
            if name=="IsLocalPlayerPRI":calls.append(name);return local
            if name=="IsReplicationInfoLoadCompleteByPRI":return ready
            if name=="IsCacheTextureLoaded":return texture
            if n.get("native")==154:return evaluate(c[0])==evaluate(c[1])
            if n.get("native")==129:return not evaluate(c[0])
            if n.get("native")==130:return bool(evaluate(c[0]))and bool(evaluate(c[1]))
            if n.get("native")==132:return bool(evaluate(c[0]))or bool(evaluate(c[1]))
            raise AssertionError(n)
        actual=bool(evaluate(guard["children"][0]))
        wanted=((mode==0 or(mode==2 and local))and not city)or demo or(ready and texture)
        assert actual==wanted
        assert len(calls)==(1 if mode==2 else 0), "Local predicate not restricted to NM2"
        cases+=1
    for n in after.nodes:
        if n["opcode"]in(18,25):
            child=n["children"][1]
            assert n["skip"]==child["end_memory"]-child["memory"]
        if n["opcode"]==24:
            child=n["children"][0]
            assert n["skip"]==child["end_memory"]-child["memory"]+1
    assert [semantic(n)for n in before.nodes if"function"in n and n.get("function",{}).get("name")!="IsLocalPlayerPRI"]==[semantic(n)for n in after.nodes if"function"in n and n.get("function",{}).get("name")!="IsLocalPlayerPRI"]
    original_local=sum(n.get("function",{}).get("name")=="IsLocalPlayerPRI"for n in before.nodes)
    current_local=sum(n.get("function",{}).get("name")=="IsLocalPlayerPRI"for n in after.nodes)
    assert current_local==original_local+1
    # Independently re-read only the exact copied config selector.
    sys.path.insert(0,str(ROOT/"core/deps"))
    codec_path=Path(r'E:\夸克\NZ2026\本体\NZ26\rate_tool\rate_switch.py')
    spec=importlib.util.spec_from_file_location("coop26_material_config",codec_path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    config=ROOT/"sandbox/host-pve-01/Client/TGame/Config/DefaultGame.ini"
    blob=config.read_bytes();plain=module.decrypt_container(blob)
    text=plain.decode("utf-16")if plain.startswith((b"\xff\xfe",b"\xfe\xff"))else plain.decode("utf8","replace")
    assert sha(blob)=="67153ee5993138c690b5b6fa550226c6a1d9cfc5b8e182c393e361bd078f43c5"
    assert text.splitlines()[1903].startswith("bUsePRIComparingDuringPlayerPreload=true")
    report=dict(project="COOP26",at_utc=datetime.now(timezone.utc).isoformat(),passed=True,
                level="Independent fixed-artifact local material-route functional experiment review; engine pending",
                candidate_sha256=sha(candidate.data),base_preload_v2_sha256=sha(base.data),
                changed_bytes=sum(a!=b for a,b in zip(base.data,candidate.data)),physical_scripts=1,
                full_package_independent_byte_reconstruction=True,actual_ast_boolean_cases=cases,
                same_local_predicate_only_called_for_nm2=True,full_context_and_short_circuit_skips_verified=True,
                new_guard_added_storage=76,new_guard_added_vm=108,new_guard_added_references=8,
                pure_log_removed=dict(original_storage=154,original_vm=186,references=8,replacement_nops=78,
                                      calls=[],only_log_string_concat_and_property_reads=True),
                selector=dict(file="copiedDefaultGame.ini",sha256=sha(blob),line=1904,section="UTGame.TGGame",
                              bUsePRIComparingDuringPlayerPreload=True,inprocess_value_not_directly_observed=True),
                scope="Only ByPRI standalone permission gains currentAvatarPRI localNM2. Original city/demo/ready-cache alternatives, legacy branch, all existing resource call arguments/order, arm load, watchdog and diagnostics remain.",
                risk="The native material processor already executes without ready/cache on NM0. Its internal behavior is unrecovered; permission for same-localNM2 is a bounded functional experiment, not a guarantee of native safety or completion.",
                restrictions="Strict one-owner only; no ready flag, timer, Pawn, mesh or GRI forced. Actual playable scene/HUD and sustained host evidence remain required.",
                runtime_verified=False,two_client_pve_verified=False)
    (ROOT/"reports/local-material-independent-review.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(dict(passed=True,sha256=sha(candidate.data),changed_bytes=report["changed_bytes"],cases=cases)))


if __name__=="__main__":main()
