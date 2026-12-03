"""Read the shipped Go panel's registered routes and room-related call targets.

This is static analysis. It neither starts a server nor submits HTTP/wire data.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core"))
from inspect_go import GoPE
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM, X86_REG_RIP


def instructions(binary, name):
    start, end, _ = next(f for f in binary.functions if f[2] == name)
    offset = binary.fileoff(start)
    return start, list(binary.disasm.disasm(binary.data[offset:offset + end-start], start))


def routes(binary, name):
    _, code = instructions(binary, name)
    route = length = handler = None
    found = []
    for ins in code:
        if ins.mnemonic == "lea" and len(ins.operands) > 1:
            op = ins.operands[1]
            if op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP:
                target = ins.address + ins.size + op.mem.disp
                if ins.op_str.startswith("rdx,"):
                    handler = binary.symbol(target)
                if ins.op_str.startswith("rbx,"):
                    route = target
        if ins.mnemonic == "mov" and ins.op_str.startswith("ecx,") and ins.operands[1].type == X86_OP_IMM:
            length = ins.operands[1].imm
        if (ins.mnemonic == "call" and ins.operands[0].type == X86_OP_IMM
                and binary.symbol(ins.operands[0].imm) == "net/http.(*ServeMux).HandleFunc"):
            if route is None or length is None or not 0 < length <= 100:
                raise ValueError("Unexpected static route-registration shape")
            offset = binary.fileoff(route)
            value = binary.data[offset:offset + length].decode("utf-8")
            if not value.startswith("/"):
                raise ValueError("Recovered route is not an HTTP path")
            found.append(dict(caller=name, address=hex(ins.address), path=value, handler=handler))
    return found


def calls(binary, name):
    start, code = instructions(binary, name)
    found = []
    for ins in code:
        if ins.mnemonic == "call" and ins.operands[0].type == X86_OP_IMM:
            symbol = binary.symbol(ins.operands[0].imm)
            if symbol and symbol.startswith("nzserver/"):
                found.append(dict(address=hex(ins.address), target=symbol))
    return dict(function=name, address=hex(start), calls=found)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    binary = GoPE(args.binary)
    result = dict(project="COOP26", level="Static Go binary analysis; no runtime endpoint test",
                  binary_sha256=hashlib.sha256(binary.data).hexdigest(), routes=[], call_evidence=[])
    for name in ("nzserver/internal/gm.(*Panel).Start", "nzserver/internal/gm.(*Ops).Mount",
                 "nzserver/internal/gm.(*Ops).mountConsole", "nzserver/internal/gm.(*AccountService).MountAuth"):
        result["routes"].extend(routes(binary, name))
    for name in ("nzserver/internal/session.startMatch", "nzserver/internal/gm.(*Ops).push",
                 "main.main.func2", "main.main.func3", "main.main.func4"):
        result["call_evidence"].append(calls(binary, name))
    result["manual_control_flow_findings"] = [
        "Ops.push requires POST and reads uin, resolves ConnRegistry.Get, invokes the built-in Ops+0x10 packet builder, then ConnHandle.SendApp. It is not a raw cmd/body HTTP interface.",
        "main.main stores its func2 closure into Ops+0x10 at 0x140615f82. func2 calls session.BuildPublishPlains at 0x14061738b; thus /api/push is the existing publish/state refresh path.",
        "No room-create or start-match route was registered by these four complete panel/auth mount functions. Room registry and start-match functions exist behind the authenticated game session path.",
        "The original v63 documentation identifies NotifyStartMatch success as the pre-existing local travel path; current bytecode analysis belongs to core."
    ]
    result["supported_http_room_start_trigger_found"] = False
    result["wire_handshake_or_body_recovered"] = False
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(dict(output=str(args.output), routes=len(result["routes"]),
                          http_room_start_trigger=False)))


if __name__ == "__main__":
    main()
