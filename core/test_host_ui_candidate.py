"""Independently validate exact PBP guard scope and preserved probe structure."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path

import build_host_ui_candidate as ui
import build_zone_diagnostics as probes
import build_listen_candidate as common
from inspect_local_travel import PackageView
from ue3_script import Decoder
from test_local_host_candidate import value
from test_zone_diagnostics import control_flow,semantic


def verify(package):
    candidate,report=ui.build(package)
    base,_=probes.build(package)
    allowed=set()
    cases=0
    details=[]
    for change in report["changes"]:
        f=next(f for f in package.function_variants(ui.PBP)if f["script_offset"]==change["script_offset"])
        start=f["script_offset"];size=f["script_storage_size"]
        old=Decoder(base[start:start+size],package);old_roots=old.decode(f["script_memory_size"])
        new=Decoder(candidate[start:start+size],package);new_roots=new.decode(f["script_memory_size"])
        old_guard=next(n for n in old_roots if n["memory"]==288)
        new_guard=next(n for n in new_roots if n["memory"]==288)
        lo,hi=change["guard_storage"]
        allowed.update(range(start+lo,start+hi))
        # Independent AST construction: preserve the original left NetMode
        # subtree and equality RHS, replace only OR's second integer operand.
        old_compare=old_guard["children"][0]
        new_compare=new_guard["children"][0]
        assert new_compare["native"]==154 and new_compare["children"][0]["native"]==158
        assert semantic(new_compare["children"][0]["children"][0])==semantic(old_compare["children"][0]["children"][0])
        constant=new_compare["children"][0]["children"][1]
        assert constant["opcode"]==0x24 and constant["value"]==1
        assert semantic(new_compare["children"][1])==semantic(old_compare["children"][1])
        assert new_guard["target"]==old_guard["target"]
        fillers=[n for n in new_roots if new_guard["end_storage"]<=n["storage"]<hi]
        assert len(fillers)==10 and all(n["opcode"]==0x0b for n in fillers)
        assert [n for n in new_roots if n["storage"]<lo]==[n for n in old_roots if n["storage"]<lo]
        assert [n for n in new_roots if n["storage"]>=hi]==[n for n in old_roots if n["storage"]>=hi]
        for mode in range(256):
            for local in (False,True):
                assert value(new_compare,mode,local)==(mode in (2,3))
                cases+=1
        edges,reachable,live=control_flow(new_roots)
        local_probe=next(n for n in new_roots if n.get("function",{}).get("name")=="ShowMoveStats")
        assert local_probe["end_memory"]==new_guard["memory"]
        start_match=next(n for n in new.nodes if n.get("function",{}).get("name")=="StartMatch")
        assert start_match["memory"]==364
        assert 343 in edges[342]  # last one-byte NOP falls into original Context.
        old_calls=[(n["memory"],n["function"])for n in old.nodes if "function"in n and n["storage"]not in range(lo,hi)]
        new_calls=[(n["memory"],n["function"])for n in new.nodes if "function"in n]
        assert old_calls==new_calls
        assert all(n["memory"]not in live for n in new_roots if n["opcode"]==0x20)
        for n in new.nodes:
            if n["opcode"]in (0x12,0x19):
                expr=n["children"][1]
                assert n["skip"]==expr["end_memory"]-expr["memory"]
        details.append({"script_offset":start,"guard_vm":[new_guard["memory"],new_guard["end_memory"]],
                        "original_start_match_call_vm":start_match["memory"],
                        "all_other_ast_nodes_identical":True,"all_context_skips_exact":True})
    differences={i for i,(a,b)in enumerate(zip(base,candidate))if a!=b}
    assert differences and differences<=allowed and len(candidate)==len(base)
    # Entire package equality outside these two guard envelopes proves loader,
    # Character callbacks, helper Return/CFG, InitGame and all diagnostics stay.
    report.update(passed=True,at_utc=datetime.now(timezone.utc).isoformat(),
                  runner="core/test_host_ui_candidate.py",guard_cases_checked=cases,
                  precise_package_difference_allowlist_verified=True,
                  package_headers_tables_and_other_scripts_unchanged=True,
                  full_ast_cfg_and_native_context_checks=details,
                  original_source_unchanged=common.sha(package.path.read_bytes())==common.SOURCE_SHA256)
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package",type=Path)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    report=verify(PackageView(args.package))
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({"passed":True,"guard_cases_checked":report["guard_cases_checked"],
                      "candidate_sha256":report["candidate_sha256"]}))
