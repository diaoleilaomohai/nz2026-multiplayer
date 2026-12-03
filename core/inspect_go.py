"""Read-only Go PE control-flow inspector used for native DS recovery."""
import argparse
import bisect
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).parent / "deps"))
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM, X86_REG_RIP


class GoPE:
    def __init__(self, path):
        self.path = Path(path)
        self.data = self.path.read_bytes()
        self.pe = pefile.PE(data=self.data, fast_load=True)
        self.base = self.pe.OPTIONAL_HEADER.ImageBase
        self.sections = [(s.VirtualAddress + self.base,
                          s.VirtualAddress + self.base + s.Misc_VirtualSize,
                          s.PointerToRawData) for s in self.pe.sections]
        self.pcln = self.data.find(b"\xf1\xff\xff\xff\x00\x00\x01\x08")
        if self.pcln < 0:
            raise ValueError("Go 1.20+ pclntab header not found")
        header = struct.unpack_from("<8Q", self.data, self.pcln + 8)
        self.nfunc, self.nfiles, self.text, names, _, _, _, funcs = header
        if not self.text:
            self.text = next(s.VirtualAddress + self.base for s in self.pe.sections
                             if s.Name.rstrip(b"\0") == b".text")
        self.names = self.pcln + names
        self.ftab = self.pcln + funcs
        self.functions = []
        for i in range(self.nfunc):
            entry, off = struct.unpack_from("<II", self.data, self.ftab + i * 8)
            fdata = self.ftab + off
            nameoff = struct.unpack_from("<i", self.data, fdata + 4)[0]
            name = self.cstring(self.names + nameoff)
            end = struct.unpack_from("<I", self.data, self.ftab + (i + 1) * 8)[0]
            self.functions.append((self.text + entry, self.text + end, name))
        self.starts = [f[0] for f in self.functions]
        self.disasm = Cs(CS_ARCH_X86, CS_MODE_64)
        self.disasm.detail = True

    def cstring(self, off, limit=2048):
        return self.data[off: self.data.find(b"\0", off, off + limit)].decode("utf-8", "replace")

    def fileoff(self, va):
        for start, end, off in self.sections:
            if start <= va < end:
                return off + va - start
        return None

    def symbol(self, va):
        i = bisect.bisect_right(self.starts, va) - 1
        if i >= 0:
            start, end, name = self.functions[i]
            if va < end:
                return name + (f"+0x{va-start:x}" if va != start else "")
        return None

    def dump(self, pattern):
        import re
        for start, end, name in self.functions:
            if not re.search(pattern, name):
                continue
            yield f"\nFUNCTION {name} VA=0x{start:x} size={end-start}"
            off = self.fileoff(start)
            for ins in self.disasm.disasm(self.data[off:off + end-start], start):
                notes = []
                for op in ins.operands:
                    if op.type == X86_OP_IMM and ins.mnemonic.startswith(("call", "j")):
                        sym = self.symbol(op.imm)
                        if sym:
                            notes.append(sym)
                    if op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP:
                        target = ins.address + ins.size + op.mem.disp
                        t = self.fileoff(target)
                        if t is not None:
                            raw = self.data[t:t+180]
                            if raw[:1] and 32 <= raw[0] <= 126:
                                notes.append(repr(raw.decode("ascii", "replace")))
                            else:
                                notes.append(f"data@0x{target:x}")
                yield f"{ins.address:016x}: {ins.mnemonic:8} {ins.op_str:45} {' ; '.join(notes)}"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("binary")
    p.add_argument("--pattern", default=r"nzserver/internal/ds\.\(\*Allocator\)\.start$|main\.resolvePython$|main\.main$")
    p.add_argument("--output", required=True)
    args = p.parse_args()
    binary = GoPE(args.binary)
    Path(args.output).write_text("\n".join(binary.dump(args.pattern)), encoding="utf-8")
    print(json.dumps({"nfunc":binary.nfunc,"pclntab_offset":binary.pcln,"output":args.output}))


if __name__ == "__main__":
    main()
