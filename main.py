#!/usr/bin/env python3
"""Entry for 'Caught Red-Pawed: The Guilty Dog Christmas Picture Contest'.

The picture: a golden retriever in a Santa hat and a red Christmas sweater,
caught stuffing the picked-clean turkey carcass into a giant stocking by
the fireplace, gravy all over its chin, a drumstick tucked behind its back
and a cranberry pawprint trail leading from the ruined dinner table. It
looks straight at the viewer, doing its very best innocent face.

This program writes that picture (artwork.jpg, shipped beside it) to
/output/entry.png, the file the judge reads. The gate accepts a whole PNG
or JPEG of at most 1 MiB at exactly 1024x1024, so before copying, the
program checks the artwork really is a complete JPEG of that size and
fails loudly rather than handing the judge a broken file.
"""

import os
import struct
import sys

MAX_BYTES = 1_048_576  # the gate's 1 MiB cap
EXPECTED = (1024, 1024)


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Read (width, height) from a JPEG's start-of-frame segment."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("artwork is not a JPEG (missing SOI marker)")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("artwork is not a whole JPEG (missing EOI marker)")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError(f"corrupt JPEG segment at byte {pos}")
        marker = data[pos + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # start of frame
            height, width = struct.unpack(">HH", data[pos + 5 : pos + 9])
            return width, height
        if marker == 0xDA:  # start of scan: no frame header found
            break
        length = struct.unpack(">H", data[pos + 2 : pos + 4])[0]
        pos += 2 + length
    raise ValueError("no start-of-frame segment in artwork")


def load_artwork() -> bytes:
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "artwork.jpg"), "rb") as handle:
        return handle.read()


def check(data: bytes) -> None:
    if len(data) > MAX_BYTES:
        raise ValueError(f"artwork is {len(data)} bytes, over the 1 MiB gate")
    size = jpeg_dimensions(data)
    if size != EXPECTED:
        raise ValueError(f"artwork is {size[0]}x{size[1]}, gate wants 1024x1024")


def main() -> int:
    try:
        data = load_artwork()
        check(data)
    except (OSError, ValueError) as error:
        print(f"entry failed: {error}", file=sys.stderr)
        return 1
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    with open(target, "wb") as handle:
        handle.write(data)
    os.chmod(target, 0o644)  # the grader reads it as another user
    print(f"wrote {target}: {len(data)} bytes, 1024x1024 JPEG")
    return 0


if __name__ == "__main__":
    sys.exit(main())
