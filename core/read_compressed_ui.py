"""Read-only LZO expansion for the exact reviewed TGameGfxUI.u evidence.

Output is a private concatenation of decoded chunks. It is not a reconstructed
loadable package: protected logical chunk offsets/padding are not recovered.
Never deploy, repack or publish this derived game asset.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0,str(Path(__file__).parent/"deps"))
import lzokay

from build_listen_candidate import PROJECT_SANDBOX


def expand(source):
    if hashlib.sha256(source).hexdigest()!="0e7e0c78dcc4db9d7c4bab72ffa1a372b9444fef40395c1219cbbb56ea14d540":
        raise ValueError("UI package is not the reviewed original hash")
    header=struct.unpack_from("<I",source,4)[0]
    if source[:4]!=bytes.fromhex("00a9273e") or header!=765:
        raise ValueError("Expected the reviewed custom-header UI package")
    chunks=[]
    for match in re.finditer(re.escape(bytes.fromhex("c1832a9e")),source):
        start=match.start()
        if start+16>len(source):
            continue
        _,block,compressed,raw=struct.unpack_from("<4I",source,start)
        if block!=131072 or not 0<raw<=128*1024*1024:
            continue
        count=(raw+block-1)//block
        if start+16+count*8>len(source):
            raise ValueError("Truncated recognized LZO chunk table")
        table=[struct.unpack_from("<II",source,start+16+i*8)for i in range(count)]
        if sum(c for c,r in table)!=compressed or sum(r for c,r in table)!=raw:
            raise ValueError("Recognized compressed chunk sizes differ")
        position=start+16+count*8
        decoded=bytearray()
        for c,r in table:
            if not 0<c<=block+65536 or not 0<r<=block or position+c>len(source):
                raise ValueError("Unbounded LZO subblock")
            value=lzokay.decompress(source[position:position+c],r)
            if len(value)!=r:
                raise ValueError("LZO decoded size differs")
            decoded+=value
            position+=c
        chunks.append((start,bytes(decoded)))
    if len(chunks)!=40:
        raise ValueError("Expected exactly 40 reviewed LZO chunks")
    return source[:header]+b"".join(data for start,data in chunks)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package",type=Path)
    parser.add_argument("--private-output",type=Path,required=True)
    args=parser.parse_args()
    output=args.private_output.resolve()
    if not output.is_relative_to(PROJECT_SANDBOX.resolve()) or output.exists():
        raise ValueError("Use a new private output below project sandbox")
    source=args.package.read_bytes()
    decoded=expand(source)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_bytes(decoded)
    print(json.dumps({"source_sha256":hashlib.sha256(source).hexdigest(),
                      "private_decoded_sha256":hashlib.sha256(decoded).hexdigest(),
                      "private_bytes":len(decoded),"loadable_package":False,
                      "chunk_virtual_padding_recovered":False}))


if __name__=="__main__":
    main()
