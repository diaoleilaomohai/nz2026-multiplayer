"""Read selected plaintext NZ26 package tables and current travel bytecode.

This is a narrow, read-only table inference for the shipped custom-header
package. It does not decode the protected header, reconstruct or write a .u.
Embedded UnrealScript sources can predate patched serialized functions.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct


class PackageView:
    def __init__(self, path):
        self.path = Path(path)
        self.data = self.path.read_bytes()
        data = self.data
        if data[:4] != bytes.fromhex("00a9273e"):
            raise ValueError("Not the expected custom-header NZ26 package")
        self.name_start = struct.unpack_from("<I", data, 4)[0]
        if not 8 <= self.name_start < 65536:
            raise ValueError("Unbounded plaintext name-table start")
        cursor = self.name_start
        self.names = []
        while cursor + 12 <= len(data):
            length = struct.unpack_from("<i", data, cursor)[0]
            if not 0 < length < 4096 or cursor + length + 12 > len(data) or data[cursor+4+length-1]:
                break
            try:
                name = data[cursor+4:cursor+4+length-1].decode("utf8")
            except UnicodeError:
                break
            if any(ord(c) < 32 for c in name):
                break
            self.names.append(name)
            cursor += length + 12
        self.import_start = cursor
        self.imports = []
        while cursor + 28 <= len(data):
            row = struct.unpack_from("<7i", data, cursor)
            if not (all(0 <= row[i] < len(self.names) for i in (0, 2, 5))
                    and row[1] == row[3] == 0 and 0 <= row[6] < 65536 and row[4] <= 0):
                break
            self.imports.append(row)
            cursor += 28
        self.export_start = cursor
        self.exports = []
        earliest_serial = len(data)
        while cursor + 68 <= earliest_serial:
            row = struct.unpack_from("<17i", data, cursor)
            if not (0 <= row[3] < len(self.names) and 0 <= row[4] < 65536
                    and row[8] >= 0 and 0 <= row[11] < 65536
                    and (row[8] == 0 or 0 < row[9] < len(data) and row[9]+row[8] <= len(data))):
                break
            if row[8]:
                earliest_serial = min(earliest_serial, row[9])
            if cursor + 68 + row[11]*4 > earliest_serial:
                break
            self.exports.append({"index":len(self.exports)+1, "table_offset":cursor, "row":row})
            cursor += 68 + row[11]*4
        self.inferred_export_end = cursor
        if not self.names or not self.exports:
            raise ValueError("The expected contiguous plaintext tables were not recovered")

    def object_name(self, index):
        if index < 0:
            return self.names[self.imports[-index-1][5]]
        if index:
            return self.names[self.exports[index-1]["row"][3]]
        return "(package)"

    def path_of(self, index):
        if index <= 0:
            return self.object_name(index)
        row = self.exports[index-1]["row"]
        return (self.path_of(row[2])+"." if row[2] else "") + self.names[row[3]]

    def function(self, qualified):
        found = [entry for entry in self.exports if self.path_of(entry["index"]) == qualified]
        if len(found) != 1:
            raise ValueError(f"Expected one qualified export, found {len(found)}: {qualified}")
        return self.function_at(found[0], found[0]["table_offset"])

    def function_at(self, entry, table_offset):
        row = struct.unpack_from("<17i",self.data,table_offset)
        qualified = self.path_of(entry["index"])
        if self.object_name(row[0]) != "Function":
            raise ValueError("Selected export is not a serialized UFunction")
        body = self.data[row[9]:row[9]+row[8]]
        # This package's selected UFunctions have no serialized property tags:
        # NetIndex(4), None FName(8), UField/UStruct header through offset 48.
        if len(body) < 63 or struct.unpack_from("<II", body, 4) != (self.names.index("None"), 0):
            raise ValueError("Unexpected serialized UFunction property preamble")
        memory_size, storage_size = struct.unpack_from("<II", body, 40)
        if storage_size + 48 + 15 != len(body):
            raise ValueError("Selected UFunction script size/tail contract differs")
        return dict(index=entry["index"],qualified=qualified,table_offset=table_offset,
                    serial_offset=row[9],serial_size=row[8],script_offset=row[9]+48,
                    script_memory_size=memory_size,script_storage_size=storage_size,
                    script=body[48:48+storage_size],body_sha256=hashlib.sha256(body).hexdigest())

    def function_variants(self, qualified):
        original = self.function(qualified)
        entry = self.exports[original["index"]-1]
        signature = self.data[original["table_offset"]:original["table_offset"]+32]
        cursor=0
        result=[]
        while (cursor:=self.data.find(signature,cursor))>=0:
            variant=self.function_at(entry,cursor)
            result.append(variant)
            cursor+=1
        return result


def evidence(package):
    selected = []
    from ue3_script import Decoder
    for qualified in ("TGOnlineMultiGameRoom.TGOnlineDelegateHandler_NotifyStartMatch",
                      "TGOnlineMultiGameRoom.ConsoleCommand", "TGGame.InitGame"):
        for function in package.function_variants(qualified):
            script = function.pop("script")
            decoder=Decoder(script,package)
            decoder.decode(function["script_memory_size"])
            function["full_script_decoded"]=True
            function["absolute_jump_targets_verified"]=True
            function["selected_string_constants"] = [
                {"file_offset":function["script_offset"]+n["storage"]+1,
                 "script_storage_offset":n["storage"],"value":n["value"]}
                for n in decoder.nodes if n["opcode"]==0x1f
                and n["value"].startswith(("?NZ","NZDIFF","open","NZLocalRoom","NZRoom"))]
            selected.append(function)
    occurrences = []
    for term in (b"NZLocalRoom",b"NZRoomMode",b"NZRoomMap",b"NZRoomSub",b"NZRoomRuleType"):
        cursor = 0
        while (cursor := package.data.find(term,cursor)) >= 0:
            owners = [f["qualified"]+"@"+hex(f["table_offset"]) for f in selected
                      if f["serial_offset"] <= cursor < f["serial_offset"]+f["serial_size"]]
            occurrences.append({"term":term.decode(),"file_offset":cursor,"exports":owners})
            cursor += len(term)
    return {"project":"COOP26", "level":"Current serialized package bytecode; no engine/network claim",
            "source":str(package.path),"source_sha256":hashlib.sha256(package.data).hexdigest(),
            "table_inference":{"name_start":package.name_start,"name_count":len(package.names),
                               "import_start":package.import_start,"import_count":len(package.imports),
                               "export_start":package.export_start,
                               "scanned_exports":len(package.exports),
                               "protected_header_decoded":False},
            "functions":selected,"url_term_owners":occurrences,
            "limitations":["Both serialized export variants are listed; active header selection is not inferred.",
                           "Contiguous plaintext tables inferred; protected header was not decoded.",
                           "Embedded source may predate current function patches.",
                           "No package mutation, engine invocation or multiplayer validation."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package",type=Path)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    result=evidence(PackageView(args.package))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({"output":str(args.output),"serialized_variants":len(result["functions"]),
                      "full_decode_and_jumps_verified":all(f["full_script_decoded"] for f in result["functions"])},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
