"""Exact outer framing recovered from the shipped Go FrameReader/sendEnc.

This module treats encrypted application content as opaque. It does not
authenticate, emulate a player or synthesize room messages.
"""
from dataclasses import dataclass
import struct

MAX_FRAME = 0x400000
HEADER_BYTES = 12


@dataclass(frozen=True)
class Frame:
    prefix: bytes
    extra_header: bytes
    body: bytes

    def encode(self) -> bytes:
        if len(self.prefix) != 4 or self.prefix[0] != 0x55:
            raise ValueError("Expected a 4-byte prefix beginning with 0x55")
        head = HEADER_BYTES + len(self.extra_header)
        if head + len(self.body) > MAX_FRAME:
            raise ValueError("Frame exceeds the shipped reader's 4 MiB limit")
        return self.prefix + struct.pack(">II", head, len(self.body)) + self.extra_header + self.body


class StreamDecoder:
    def __init__(self):
        self.buffer = bytearray()

    def feed(self, data: bytes) -> list[Frame]:
        self.buffer.extend(data)
        frames = []
        while len(self.buffer) >= HEADER_BYTES:
            if self.buffer[0] != 0x55:
                raise ValueError("Frame stream is desynchronized: expected 0x55")
            head, body_length = struct.unpack_from(">II", self.buffer, 4)
            total = head + body_length
            if head < HEADER_BYTES or total > MAX_FRAME:
                raise ValueError("Invalid outer header/body lengths")
            if len(self.buffer) < total:
                break
            frames.append(Frame(bytes(self.buffer[:4]), bytes(self.buffer[12:head]),
                                bytes(self.buffer[head:total])))
            del self.buffer[:total]
        return frames

    def finish(self):
        if self.buffer:
            raise ValueError("Stream ended inside an outer frame")


def encode_server_encrypted_body(body: bytes) -> bytes:
    """Match sendEnc's outer bytes only; caller must supply already encrypted body."""
    return Frame(b"\x55\x0e\x00\x04", b"", body).encode()
