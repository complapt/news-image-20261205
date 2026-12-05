#!/usr/bin/env python3
"""Entry for make.fun news-image-20261205.

The page is already drawn and ships in this repository as entry.png: a
single 1024x1024 sheet that sums up Saturday 5 December 2026 — a US F-16
lost off the Strait of Hormuz while tankers burned off Fujairah, gunmen
holding two dozen hostage at the Reko Diq mine in Pakistan, and Kyiv
counting 148 missiles and drones fired at Ukraine overnight, with the UN
calling this El Nino the strongest on record. Twenty-four stories in
all: three leads, fifteen pictures, six briefs, a UTC timeline of the
day's real publication times, the day in numbers, a dotted world map,
and a date check that names what was left out and what had not happened
yet.

This program renders nothing and touches no network. It checks the
bundled PNG (signature, size, dimensions, chunk CRCs, IEND trailer),
then writes an exact copy to /output/entry.png. Running it twice
produces the same bytes both times.
"""
import hashlib
import shutil
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMAGE = HERE / "entry.png"
OUT_PATH = Path("/output/entry.png")

LIMIT_BYTES = 1_048_576
WANT = (1024, 1024)
SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _chunk(data, offset):
    """Split one PNG chunk at offset into (type, payload, crc, next_offset)."""
    if offset + 8 > len(data):
        raise ValueError("entry.png is truncated inside a chunk header")
    size = int.from_bytes(data[offset:offset + 4], "big")
    end = offset + 12 + size
    if end > len(data):
        raise ValueError("entry.png is truncated inside a chunk payload")
    kind = data[offset + 4:offset + 8]
    payload = data[offset + 8:offset + 8 + size]
    crc = int.from_bytes(data[offset + 8 + size:end], "big")
    return kind, payload, crc, end


def verify(path):
    """Return a dict of facts about the bundled PNG, or raise ValueError."""
    raw = path.read_bytes()
    if len(raw) > LIMIT_BYTES:
        raise ValueError(f"entry.png is {len(raw)} bytes, over the 1 MiB limit")
    if raw[:8] != SIGNATURE:
        raise ValueError("entry.png does not start with the PNG signature")
    offset = 8
    width = height = None
    saw_idat = False
    while offset < len(raw):
        kind, payload, crc, nxt = _chunk(raw, offset)
        if zlib.crc32(kind + payload) & 0xFFFFFFFF != crc:
            raise ValueError(
                "entry.png %s chunk fails its CRC check"
                % kind.decode("latin-1"))
        if offset == 8 and kind != b"IHDR":
            raise ValueError("entry.png has no IHDR chunk where one belongs")
        if kind == b"IHDR":
            if offset != 8 or len(payload) != 13:
                raise ValueError("entry.png IHDR chunk is misplaced or malformed")
            width = int.from_bytes(payload[0:4], "big")
            height = int.from_bytes(payload[4:8], "big")
            if (width, height) != WANT:
                raise ValueError(
                    f"entry.png is {width}x{height}, expected 1024x1024")
        elif kind == b"IDAT":
            saw_idat = True
        elif kind == b"IEND":
            if len(payload) != 0:
                raise ValueError("entry.png IEND chunk carries a payload")
            if nxt != len(raw):
                raise ValueError("entry.png has trailing bytes after IEND")
            if not saw_idat:
                raise ValueError("entry.png has no image data (IDAT) chunk")
            return {"bytes": len(raw), "width": width, "height": height,
                    "sha256": hashlib.sha256(raw).hexdigest()}
        offset = nxt
    raise ValueError("entry.png has no IEND trailer")


def main():
    info = verify(IMAGE)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(IMAGE, OUT_PATH)
    written = OUT_PATH.read_bytes()
    if len(written) != info["bytes"]:
        raise ValueError("output is %d bytes, expected %d"
                         % (len(written), info["bytes"]))
    if hashlib.sha256(written).hexdigest() != info["sha256"]:
        raise ValueError("output bytes differ from entry.png")
    print("wrote %s: %d bytes, %dx%d, sha256 %s"
          % (OUT_PATH, info["bytes"], info["width"], info["height"],
             info["sha256"][:16]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
