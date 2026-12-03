"""Bounded decoder for the UE3 tokens used by NZ26 room travel functions.

Object references occupy four bytes on disk and eight bytes in this x64 VM;
jump offsets use VM positions. Unsupported tokens fail closed.
"""
from __future__ import annotations

import struct


class ScriptError(ValueError):
    pass


class Decoder:
    def __init__(self, script, package):
        self.data=script
        self.package=package
        self.position=0
        self.memory=0
        self.nodes=[]

    def read(self,n,memory=None):
        if n<0 or self.position+n>len(self.data):
            raise ScriptError(f"Truncated operand at storage 0x{self.position:x}")
        value=self.data[self.position:self.position+n]
        self.position+=n
        self.memory+=n if memory is None else memory
        return value

    def number(self,n=4,signed=False):
        return int.from_bytes(self.read(n),"little",signed=signed)

    def obj(self):
        index=int.from_bytes(self.read(4,8),"little",signed=True)
        return {"index":index,"name":self.package.path_of(index) if index>0 else self.package.object_name(index)}

    def name(self):
        index,number=struct.unpack("<II",self.read(8))
        return {"index":index,"number":number,"name":self.package.names[index]}

    def args(self):
        result=[]
        while self.position<len(self.data):
            result.append(self.expr())
            if result[-1]["opcode"]==0x16:
                return result
        raise ScriptError("Function arguments have no EndFunctionParms")

    def expr(self):
        node={"storage":self.position,"memory":self.memory}
        token=self.number(1)
        node["opcode"]=token
        self.nodes.append(node)
        children=[]
        if token in (0x00,0x01,0x02,0x29,0x48,0x3a):
            node["object"]=self.obj()
        elif token in (0x04,0x2d,0x36,0x51):
            children=[self.expr()]
        elif token==0x0e:
            node["property"]=self.obj()
            children=[self.expr()]
        elif token==0x06:
            node["target"]=self.number(2)
        elif token==0x07:
            node["target"]=self.number(2)
            children=[self.expr()]
        elif token in (0x0f,0x10,0x14,0x1a,0x44):
            children=[self.expr(),self.expr()]
        elif token in (0x12,0x19):
            children=[self.expr()]
            node["skip"]=self.number(2)
            node["property"]=self.obj()
            node["property_type"]=self.number(1)
            children.append(self.expr())
        elif token in (0x13,0x2e,0x52):
            node["object"]=self.obj()
            children=[self.expr()]
        elif token==0x18:
            node["skip"]=self.number(2)
            children=[self.expr()]
        elif token in (0x1b,0x37):
            node["function"]=self.name()
            children=self.args()
        elif token==0x1c:
            node["function"]=self.obj()
            children=self.args()
        elif token==0x1d:
            node["value"]=self.number(4,True)
        elif token==0x1e:
            node["value"]=struct.unpack("<f",self.read(4))[0]
        elif token in (0x1f,0x34):
            unit=1 if token==0x1f else 2
            value=bytearray()
            while (char:=self.read(unit))!=bytes(unit):
                value+=char
            node["value"]=value.decode("latin1" if unit==1 else "utf-16-le")
        elif token==0x20:
            node["object"]=self.obj()
        elif token in (0x21,0x4b):
            node["name"]=self.name()
        elif token in (0x22,0x23):
            node["value"]=self.read(12).hex()
        elif token in (0x24,0x2c):
            node["value"]=self.number(1)
        elif token in (0x32,0x33):
            node["object"]=self.obj()
            children=[self.expr(),self.expr()]
        elif token==0x35:
            node["member"]=self.obj()
            node["struct"]=self.obj()
            node["copy"]=self.number(1)
            node["modify"]=self.number(1)
            children=[self.expr()]
        elif token==0x38:
            node["cast"]=self.number(1)
            children=[self.expr()]
        elif token in (0x39,0x40):
            children=[self.expr(),self.expr(),self.expr()]
            children.append(self.expr())
            if children[-1]["opcode"]!=0x16:
                raise ScriptError("Array insert/remove missing EndFunctionParms")
        elif token==0x45:
            children=[self.expr()]
            node["true_skip"]=self.number(2)
            children.append(self.expr())
            node["false_skip"]=self.number(2)
            children.append(self.expr())
        elif token in (0x46,0x47,0x55,0x56):
            children=[self.expr()]
            node["skip"]=self.number(2)
            children+=self.args()
        elif token==0x54:
            children=[self.expr(),self.expr(),self.expr()]
            if children[-1]["opcode"]!=0x16:
                raise ScriptError("Array add missing EndFunctionParms")
        elif token==0x49:
            node["skip"]=self.number(2)
            children=[self.expr(),self.expr()]
        elif token==0x43:
            node["delegate_name"]=self.name()
            node["delegate_property"]=self.obj()
        elif token>=0x60:
            node["native"]=((token-0x60)*256+self.number(1)) if token<0x70 else token
            children=self.args()
        elif token not in (0x08,0x0b,0x15,0x16,0x17,0x25,0x26,0x27,0x28,0x2a,0x30,0x31,0x3f,0x4a,0x53):
            raise ScriptError(f"Unsupported token 0x{token:02x} at storage 0x{node['storage']:x}/VM 0x{node['memory']:x}")
        node["end_storage"]=self.position
        node["end_memory"]=self.memory
        if children:
            node["children"]=children
        return node

    def decode(self,expected_memory=None):
        roots=[]
        while self.position<len(self.data):
            roots.append(self.expr())
        if expected_memory is not None and self.memory!=expected_memory:
            raise ScriptError(f"Decoded VM size {self.memory} differs from declared {expected_memory}")
        boundaries={n["memory"] for n in roots}
        for node in self.nodes:
            if "target" in node and node["target"] not in boundaries:
                raise ScriptError(f"Jump at VM 0x{node['memory']:x} targets non-statement 0x{node['target']:x}")
        return roots
