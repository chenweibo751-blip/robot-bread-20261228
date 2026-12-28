#!/usr/bin/env python3
"""Proud of the Lopsided Loaf -- one-image entry runner.

``entry.png`` holds the picture: a flour-dusted kitchen robot in oversized
oven mitts holding up a sourdough loaf bigger (and more lopsided) than its
head.  This script is the delivery mechanism the bounty asks for -- it
inspects the loaf before serving it:

* the file must be a real PNG (signature + IHDR + at least one IDAT),
* exactly 1024x1024 pixels,
* at most 1 MiB on disk,

and then copies it to ``$MAKEFUN_OUTPUT_DIR/entry.png``, falling back to
``/output/entry.png``.  A SHA-256 fingerprint is printed so the delivered
bytes can be matched against the committed ones at a glance.

Standard library only; no installation step.
"""

import hashlib
import os
import shutil
import struct
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "entry.png"

SIGNATURE = b"\x89PNG\r\n\x1a\n"
REQUIRED_WIDTH = 1024
REQUIRED_HEIGHT = 1024
SIZE_LIMIT = 1 << 20  # 1 MiB

# Colour types defined by the PNG spec, for a friendlier report.
COLOUR_TYPES = {
    0: "greyscale",
    2: "truecolour",
    3: "indexed",
    4: "greyscale+alpha",
    6: "truecolour+alpha",
}


@dataclass(frozen=True)
class Inspection:
    """What the pre-delivery check learned about entry.png."""

    byte_count: int
    width: int
    height: int
    bit_depth: int
    colour_type: int
    sha256: str

    def describe(self) -> str:
        colour = COLOUR_TYPES.get(self.colour_type, f"type {self.colour_type}")
        return (
            f"{self.width}x{self.height}, {self.bit_depth}-bit {colour}, "
            f"{self.byte_count} bytes, sha256 {self.sha256[:16]}..."
        )


def inspect(path: Path) -> Inspection:
    """Validate *path* against the bounty rules or raise ValueError."""
    if not path.is_file():
        raise ValueError(f"{path.name} is missing next to main.py")

    data = path.read_bytes()
    if len(data) > SIZE_LIMIT:
        raise ValueError(
            f"{path.name} is {len(data)} bytes; the limit is {SIZE_LIMIT}"
        )
    if len(data) < 33 or not data.startswith(SIGNATURE):
        raise ValueError(f"{path.name} does not look like a PNG file")
    if data[12:16] != b"IHDR":
        raise ValueError("first PNG chunk is not IHDR")
    if b"IDAT" not in data:
        raise ValueError("no IDAT chunk found; the PNG carries no image data")
    # A complete PNG ends with the fixed 12-byte IEND chunk; without it
    # the file was probably cut short mid-transfer.
    if not data.endswith(b"\x00\x00\x00\x00IEND\xaeB`\x82"):
        raise ValueError("PNG does not end with IEND; it may be truncated")

    width, height, bit_depth, colour_type = struct.unpack_from(
        ">IIBB", data, 16
    )
    if (width, height) != (REQUIRED_WIDTH, REQUIRED_HEIGHT):
        raise ValueError(
            f"image is {width}x{height}; "
            f"the bounty wants {REQUIRED_WIDTH}x{REQUIRED_HEIGHT}"
        )

    return Inspection(
        byte_count=len(data),
        width=width,
        height=height,
        bit_depth=bit_depth,
        colour_type=colour_type,
        sha256=hashlib.sha256(data).hexdigest(),
    )


def deliver(source: Path) -> Path:
    """Copy the validated image into the output directory."""
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / "entry.png"
    shutil.copyfile(source, destination)
    destination.chmod(0o644)
    return destination


def main() -> int:
    try:
        report = inspect(SOURCE)
    except ValueError as error:
        print(f"cannot serve this loaf: {error}", file=sys.stderr)
        return 1

    destination = deliver(SOURCE)
    print(f"inspected entry.png: {report.describe()}")
    print(f"served to {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
