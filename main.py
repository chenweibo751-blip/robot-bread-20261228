#!/usr/bin/env python3
"""Validate entry.png (1024x1024 PNG, <=1 MiB) and copy it to the output dir."""
import os
import shutil
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "entry.png"
MAX_BYTES = 1024 * 1024


def check_source() -> None:
    data = SOURCE.read_bytes()
    if len(data) > MAX_BYTES:
        raise SystemExit(f"entry.png is {len(data)} bytes, exceeds 1 MiB")
    if not data.startswith(b"\x89PNG\r\n\x1a\n") or data[12:16] != b"IHDR":
        raise SystemExit("entry.png is not a PNG with an IHDR header")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (1024, 1024):
        raise SystemExit(f"entry.png is {width}x{height}, expected 1024x1024")


def main() -> None:
    check_source()
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "entry.png"
    shutil.copyfile(SOURCE, target)
    target.chmod(0o644)
    print(f"wrote {target} ({target.stat().st_size} bytes, 1024x1024)")


if __name__ == "__main__":
    main()
