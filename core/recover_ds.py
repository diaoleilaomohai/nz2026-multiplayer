"""Extract native DS static argument templates without executing the game."""
from inspect_go import GoPE
import json
from pathlib import Path
import struct

g = GoPE(r"E:\夸克\NZ2026\本体\NZ26\Server\nzserver-gm.exe")

def go_string(va, length):
    off = g.fileoff(va)
    if off is None or length > 4096:
        return None
    return g.data[off:off+length].decode("utf-8", "replace")

out = {"argument_template": []}
for i in range(22):
    off = g.fileoff(0x140723c98 + i * 16)
    ptr, length = struct.unpack_from("<QQ", g.data, off)
    out["argument_template"].append({"i":i,"ptr":hex(ptr),"len":length,"str":go_string(ptr, length)})
out["config_template"] = []
for i in range(6):
    off = g.fileoff(0x14071fd40 + i * 16)
    ptr, length = struct.unpack_from("<QQ", g.data, off)
    out["config_template"].append({"i":i,"ptr":hex(ptr),"len":length,"str":go_string(ptr,length)})
Path(__file__).with_name("ds-recovered.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),encoding="utf-8")
print(json.dumps(out,ensure_ascii=False,indent=2))
