"""Execute decoded URL expressions/branches, without running NZ26 or a VM.

Reads the reviewed original package and private candidate. These checks validate
the patch transformation and selected bytecode semantics, not UE3 networking.
"""
from __future__ import annotations

import argparse
import copy
from datetime import datetime,timezone
import json
from pathlib import Path
import unittest

import build_listen_candidate as patch
from inspect_local_travel import PackageView
from ue3_script import Decoder,ScriptError


def evaluate(node,environment):
    op=node["opcode"]
    children=node.get("children",[])
    args=[n for n in children if n["opcode"]!=0x16]
    if op in (0x00,0x01,0x02):
        return environment[node["object"]["name"].split(".")[-1]]
    if op in (0x12,0x19):
        return evaluate(children[-1],environment)
    if op==0x20:
        return node["object"]["name"]
    if op==0x35:
        return evaluate(children[0],environment)[node["member"]["name"].split(".")[-1]]
    if op==0x21:
        return node["name"]["name"]
    if op==0x10:
        return evaluate(children[1],environment)[evaluate(children[0],environment)]
    if op==0x47:
        array,field,value=[evaluate(n,environment) for n in args]
        return next((i for i,row in enumerate(array) if row[field]==value),-1)
    if op in (0x1f,0x1d,0x24):
        return node["value"]
    if op==0x38:
        value=evaluate(children[0],environment)
        if node["cast"]==0x53:
            return str(value)
        if node["cast"] in (0x3a,0x4a):
            return int(value or 0)
    if op==0x1b and node["function"]["name"]=="ParseOption":
        options,key=[evaluate(n,environment) for n in args]
        return next((x.split("=",1)[1] for x in options.split("?")
                     if x.lower().startswith(key.lower()+"=")),"")
    if "native" in node:
        values=[evaluate(n,environment) for n in args]
        if node["native"]==0x70:
            return values[0]+values[1]
        if node["native"]==0xa8:
            return values[0]+" "+values[1]
        if node["native"]==0x9a:
            return values[0]==values[1]
        if node["native"]==0x96:
            return values[0]<values[1]
        if node["native"]==232:
            environment["captured_log"]=values[0]
            return None
    raise AssertionError(f"Unsupported evaluator operation: {node}")


def run_travel(function,package,environment,script=None):
    decoder,roots=patch.decode(function,package,script)
    by_memory={n["memory"]:n for n in roots}
    current=7407
    trace=[]
    for _ in range(40):
        if current==2136:
            return environment["OpenCmd"],trace,environment["captured_log"]
        node=by_memory[current]
        trace.append(current)
        if node["opcode"]==6:
            current=node["target"]
            continue
        if node["opcode"]==0x0f:
            target,value=node["children"]
            environment[target["object"]["name"].split(".")[-1]]=evaluate(value,environment)
        else:
            evaluate(node,environment)
        current=node["end_memory"]
    raise AssertionError("Travel branch did not return to the original Uin/member continuation")


class ListenCandidateChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package=PackageView(cls.package_path)
        cls.candidate,cls.report=patch.build(cls.package)

    def test_actual_two_table_functions_and_sizes(self):
        self.assertEqual(len(self.candidate),len(self.package.data))
        self.assertEqual(patch.sha(self.package.data),patch.SOURCE_SHA256)
        self.assertEqual(self.report["function_variants_changed"],4)
        self.assertEqual(self.report["different_bytes"],306)
        for q in (patch.TRAVEL,patch.INIT):
            for f in self.package.function_variants(q):
                start=f["script_offset"]
                patch.decode(f,self.package,self.candidate[start:start+len(f["script"])])

    def test_actual_url_expressions_keep_every_room_option(self):
        for mode,map_id,submode,map_name in ((260,457,4097,"AD34-Capital_340_Main"),
                                             (260,113,4099,"AD-Capital_20_Main")):
            settings=dict(ModeId=mode,MapId=map_id,SubModeId=submode,RuleType=1,RuleValue=30,
                          RespawnTime=7,MoneyType=2,Flags=0)
            environment={"OpenCmd":"", "RoomInfo":{"GameSettings":settings},
                         "GameMapSettings":[{"MapId":map_id,"MapName":map_name}]}
            expected=(f"open {map_name}?NZLocalRoom=1?NZRoomMode={mode}?NZRoomMap={map_id}"
                      f"?NZRoomSub={submode}?NZRoomRuleType=1?NZRoomRuleValue=30?NZRoomRespawnTime=7"
                      "?NZRoomMoneyType=2?NZRoomFlags=0")
            for f in self.package.function_variants(patch.TRAVEL):
                original,_,_=run_travel(f,self.package,copy.deepcopy(environment))
                start=f["script_offset"]
                candidate,trace,log=run_travel(f,self.package,copy.deepcopy(environment),
                                              self.candidate[start:start+len(f["script"])])
                self.assertEqual(original,expected)
                self.assertEqual(candidate,expected.replace("?NZLocalRoom",patch.EXTRA_OPTIONS.decode()+"?NZLocalRoom",1))
                self.assertEqual(log,"NZDIFF travel="+candidate)
                self.assertEqual(trace[0],7407)
                self.assertEqual(trace[-2:],[7404,6956])

    def test_authority_guard_excludes_network_clients_and_preserves_local_opt_in(self):
        for f in self.package.function_variants(patch.INIT):
            start=f["script_offset"]
            _,roots=patch.decode(f,self.package,self.candidate[start:start+len(f["script"])])
            guard=next(n for n in roots if n["memory"]==123)
            optin=next(n for n in roots if n["storage"]==guard["end_storage"])
            for netmode in range(256):
                for local in (0,1):
                    environment={"WorldInfo":None,"NetMode":netmode,"Options":f"?NZLocalRoom={local}"}
                    allowed=(evaluate(guard["children"][0],environment)
                             and evaluate(optin["children"][0],environment))
                    self.assertEqual(allowed,netmode<=2 and local==1)

    def test_native_less_than_confirmed_by_actual_training_array_loop(self):
        ui=PackageView(self.package_path.with_name("TGameGfxUI_New.u"))
        function=ui.function("TGUI_ModeGuide_New.IsFinishTrain")
        decoder=Decoder(function["script"],ui)
        roots=decoder.decode(function["script_memory_size"])
        comparison=next(n for n in roots if n["memory"]==11)["children"][0]
        self.assertEqual(comparison["native"],150)
        self.assertEqual(comparison["children"][0]["object"]["name"].split(".")[-1],"I")
        self.assertEqual(comparison["children"][1]["opcode"],0x36)
        data=ui.data
        source_start=data.index("class TGUI_ModeGuide_New".encode("utf-16-le"))
        source_end=next(i for i in range(source_start,len(data)-1,2) if data[i:i+2]==b"\0\0")
        source=data[source_start:source_end].decode("utf-16-le")
        self.assertIn("i<OnlineClient.LocalPlayerData.stPlayLocalMatchInfo.MatchInfoList.Length",source)
        # Exactly at array length the loop must stop, ruling out the erroneous
        # <= interpretation used by the withdrawn v1 evaluator.
        native_less={"opcode":0x96,"native":150,"children":[{"opcode":0x24,"value":3},
                                                                  {"opcode":0x24,"value":3}]}
        self.assertFalse(evaluate(native_less,{}))

    def test_modified_source_hash_is_rejected(self):
        altered=copy.copy(self.package)
        altered.data=bytes([self.package.data[0]^1])+self.package.data[1:]
        with self.assertRaisesRegex(ValueError,"exact reviewed"):
            patch.build(altered)

    def test_non_statement_jump_is_rejected(self):
        f=self.package.function_variants(patch.TRAVEL)[0]
        script=bytearray(f["script"])
        decoder,roots=patch.decode(f,self.package)
        jump=next(n for n in roots if n["memory"]==7407)
        script[jump["storage"]+1:jump["storage"]+3]=(7811).to_bytes(2,"little")
        with self.assertRaisesRegex(ScriptError,"non-statement"):
            Decoder(bytes(script),self.package).decode(f["script_memory_size"])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package",type=Path)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    ListenCandidateChecks.package_path=args.package
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ListenCandidateChecks))
    report=dict(ListenCandidateChecks.report)
    report.update(runner="core/test_listen_candidate.py",at_utc=datetime.now(timezone.utc).isoformat(),
                  passed=result.testsRun-len(result.failures)-len(result.errors),
                  failed=len(result.failures)+len(result.errors),
                  source_file_unchanged=patch.sha(args.package.read_bytes())==patch.SOURCE_SHA256,
                  checks=["Both export variants: complete bytecode, exact VM sizes, valid absolute jumps",
                          "Actual decoded map/room URL expressions preserve every NZ option for two different maps/submodes",
                          "Actual relocated jump path constructs URL and logs it before the original Uin/member continuation",
                          "All byte NetMode values: only 0/1/2 allowed with NZLocalRoom=1; values 3..255 rejected",
                          "Native 150 (<) independently matched to current IsFinishTrain array-loop bytecode and its embedded source",
                          "Modified original package hash rejected; invalid absolute jump rejected"],
                  engine_run_verified=False)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    return 0 if result.wasSuccessful() else 1


if __name__=="__main__":
    raise SystemExit(main())
