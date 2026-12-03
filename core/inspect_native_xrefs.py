"""Locate native UE3 string references, with PE unwind function bounds."""
import argparse
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).parent / "deps"))
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("binary")
p.add_argument("--file-offset", type=lambda x:int(x,0), action="append", required=True)
p.add_argument("--output", type=Path, required=True)
a = p.parse_args()
d = Path(a.binary).read_bytes()
pe = pefile.PE(data=d)
base = pe.OPTIONAL_HEADER.ImageBase
targets = {base + pe.get_rva_from_offset(x):x for x in a.file_offset}
out = []
dis = Cs(CS_ARCH_X86, CS_MODE_64)
for s in pe.sections:
    if not s.Characteristics & 0x20000000:
        continue
    raw = s.get_data()
    start = s.VirtualAddress + base
    for match in re.finditer(rb"[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]....",raw,re.S):
        off = match.start()
        va = start + off
        target = va + 7 + struct.unpack_from("<i",raw,off+3)[0]
        if target not in targets:
            continue
        functions = [f for f in getattr(pe,"DIRECTORY_ENTRY_EXCEPTION",[]) if
                     base+f.struct.BeginAddress <= va < base+f.struct.EndAddress]
        out.append(f"\nXREF VA=0x{va:x} TARGET_OFFSET=0x{targets[target]:x}")
        if functions:
            f = functions[0].struct
            begin,end=base+f.BeginAddress,base+f.EndAddress
            out.append(f"FUNCTION 0x{begin:x}..0x{end:x} size={end-begin}")
        else:
            begin,end=va-0x80,va+0xc0
        begin = max(begin, va-0x100)
        end = min(end, va+0x180)
        code = d[pe.get_offset_from_rva(begin-base):pe.get_offset_from_rva(end-base)]
        out.extend(f"{i.address:016x}: {i.mnemonic:8} {i.op_str}" for i in dis.disasm(code,begin))
a.output.write_text("\n".join(out),encoding="utf-8")
print(f"Wrote {len(out)} lines to {a.output}")
