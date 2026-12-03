"""Read NZ26 TDR constant/type metadata without loading game code."""
from pathlib import Path
import argparse
import json
import struct


class Metadata:
    def __init__(self, path):
        self.data = Path(path).read_bytes()
        if self.u32(4) != 0x40 or self.u64(8) != len(self.data):
            raise ValueError("Unrecognized TDR x64 header")
        self.base = self.data.index(b"EYN_YES\0") - self.u64(0x78)
        self.constants = {self.string(self.u64(pos)): self.u64(pos + 8)
                          for pos in range(self.base, self.base + self.u64(0x58), 32)}
        self.types = {self.string(self.u64(pos)): self.base + self.u64(pos + 8)
                      for pos in range(self.base + self.u64(0x60),
                                       self.base + self.u64(0x68), 16)}

    def u32(self, off):
        return struct.unpack_from("<I", self.data, off)[0]

    def u64(self, off):
        return struct.unpack_from("<Q", self.data, off)[0]

    def string(self, off):
        if off == 0xFFFFFFFFFFFFFFFF:
            return None
        pos = self.base + off
        return self.data[pos:self.data.index(b"\0", pos)].decode("gbk", "replace")

    def describe(self, name):
        start = self.types[name]
        count = self.u64(start + 0x40)
        if count > 10000:
            raise ValueError("Unreasonable field count")
        reverse = {v:k for k,v in self.types.items()}
        fields = []
        for i in range(count):
            off = start + (i + 1) * 0x130
            nested = self.u64(off + 0xC8)
            fields.append({"name":self.string(self.u64(off + 0x10)),
                           "type_id":self.u32(off + 8),
                           "memory_bytes":self.u64(off + 0x18),
                           "array_capacity":self.u64(off + 0x40),
                           "nested_type":reverse.get(self.base + nested)})
        return fields


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tdr")
    p.add_argument("--contains", default="AD34")
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    t = Metadata(a.tdr)
    result = {"constants":{k:v for k,v in t.constants.items() if a.contains.casefold() in k.casefold()},
              "types":{k:t.describe(k) for k,v in t.types.items() if a.contains.casefold() in k.casefold()}}
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if a.output:
        a.output.parent.mkdir(parents=True, exist_ok=True)
        a.output.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
