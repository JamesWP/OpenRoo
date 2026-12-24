#!/usr/bin/env python3
"""Bakes the sculpts into tools/freeassets/sculpted, which gen_assets.py reads:
a .txt of the skin and skeleton and a .png of the texture for each.  Needs g++;
only for changing a sculpt, as the baked files are checked in.

    python3 tools/sculpt/bake.py [name...]
"""
import glob
import os
import struct
import subprocess
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "freeassets", "sculpted")


def png(ppm):
    data = open(ppm, "rb").read()
    head, body = data.split(b" 255\n", 1)
    w, h = map(int, head.split()[1:])
    rows, above = [], bytes(w * 3)
    for y in range(h):
        line = body[y * w * 3:(y + 1) * w * 3]
        rows.append(b"\2" + bytes((a - b) & 255 for a, b in zip(line, above)))     # the "up" filter
        above = line

    def chunk(kind, b):
        return struct.pack(">I", len(b)) + kind + b + struct.pack(">I", zlib.crc32(kind + b))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) \
        + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b"")


def main():
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tool = os.path.join(tmp, "sculpt")
        subprocess.check_call(["g++", "-O2", "-std=c++17", "-pthread", "-o", tool] + sorted(glob.glob(os.path.join(HERE, "*.cpp"))))
        subprocess.check_call([tool, OUT] + sys.argv[1:])
    for ppm in glob.glob(os.path.join(OUT, "*.ppm")):
        with open(ppm[:-4] + ".png", "wb") as f:
            f.write(png(ppm))
        os.remove(ppm)


if __name__ == "__main__":
    main()
