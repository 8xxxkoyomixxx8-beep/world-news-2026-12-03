#!/usr/bin/env python3
"""Entry point for the news-image-20261203 entry.

Validates the bundled entry.png as a whole, well-formed PNG within
the competition limits (at most 1024x1024 pixels, at most 1 MiB),
then copies it to the output directory and reads it back to prove
the copy is byte for byte identical. Standard library only.
"""

import os
import struct
import sys
import zlib

MAX_BYTES = 1_048_576
MAX_DIM = 1024
SIGNATURE = b"\x89PNG\r\n\x1a\n"


def fail(msg):
    print("error:", msg, file=sys.stderr)
    return 1


def validate(data):
    """Return None if data is a valid, in-limits PNG, else a reason."""
    if len(data) > MAX_BYTES:
        return "file is %d bytes, over the %d byte limit" % (len(data),
                                                             MAX_BYTES)
    if not data.startswith(SIGNATURE):
        return "missing PNG signature"
    pos = len(SIGNATURE)
    seen_idat = False
    first = True
    while pos < len(data):
        if pos + 8 > len(data):
            return "truncated chunk header at offset %d" % pos
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype = data[pos + 4:pos + 8]
        end = pos + 8 + length + 4
        if end > len(data):
            return "truncated chunk %r at offset %d" % (ctype, pos)
        payload = data[pos + 8:pos + 8 + length]
        (stored_crc,) = struct.unpack(">I", data[pos + 8 + length:end])
        actual_crc = zlib.crc32(ctype + payload) & 0xFFFFFFFF
        if actual_crc != stored_crc:
            return "CRC mismatch in chunk %r" % ctype
        if first:
            if ctype != b"IHDR" or length != 13:
                return "first chunk is not a 13-byte IHDR"
            width, height = struct.unpack(">II", payload[0:8])
            if width == 0 or height == 0:
                return "zero-sized image"
            if width > MAX_DIM or height > MAX_DIM:
                return "image is %dx%d, over the %d pixel limit" % (
                    width, height, MAX_DIM)
            first = False
        if ctype == b"IDAT":
            seen_idat = True
        if ctype == b"IEND":
            if not seen_idat:
                return "no IDAT chunk before IEND"
            return None
        pos = end
    return "no IEND chunk"


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    try:
        with open(src, "rb") as fh:
            data = fh.read()
    except OSError as exc:
        return fail("cannot read %s: %s" % (src, exc))

    problem = validate(data)
    if problem is not None:
        return fail("entry.png is invalid: " + problem)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "entry.png")
    with open(dest, "wb") as fh:
        fh.write(data)

    with open(dest, "rb") as fh:
        back = fh.read()
    if back != data:
        return fail("read-back of %s does not match the source" % dest)

    print("ok: %s (%d bytes) written to %s" % (src, len(data), dest))
    return 0


if __name__ == "__main__":
    sys.exit(main())
