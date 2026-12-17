#!/usr/bin/env python3
"""Write the shipped cat-on-the-keyboard picture to the output path.

The repository ships one finished image, ``entry.png``: an orange tabby
caught on a keyboard, one paw on the keys and the other raised in
denial. Running this program validates that image — PNG signature,
1024x1024 dimensions, size within 1 MiB — and copies its bytes to
``/output/entry.png``. The output is therefore exactly the picture in
the repo on every run, using only the standard library and no network.
"""

from __future__ import annotations

import os
import struct
import sys
from pathlib import Path

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1024 * 1024  # 1 MiB
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
DEFAULT_OUTPUT = Path("/output/entry.png")


def shipped_image_path() -> Path:
    """Return the path of the image shipped beside this program."""
    return Path(__file__).resolve().parent / "entry.png"


def read_png_dimensions(data: bytes) -> tuple[int, int]:
    """Parse the width and height from a PNG header.

    A PNG starts with an 8-byte signature, then the IHDR chunk: a
    4-byte length, the chunk type ``IHDR``, and the image width and
    height as big-endian 32-bit integers. Reading those fields directly
    avoids depending on any imaging library just to sanity-check size.
    """
    if len(data) < 24 or not data.startswith(PNG_SIGNATURE):
        raise ValueError("shipped file is not a PNG image")
    if data[12:16] != b"IHDR":
        raise ValueError("PNG is missing its IHDR header chunk")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def validate_image(data: bytes) -> None:
    """Raise ValueError unless the bytes are the expected picture."""
    if not data:
        raise ValueError("shipped image is empty")
    if len(data) > MAX_BYTES:
        raise ValueError(
            f"shipped image is {len(data)} bytes, over the {MAX_BYTES}-byte limit"
        )
    width, height = read_png_dimensions(data)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(
            f"shipped image is {width}x{height}, "
            f"expected {EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )


def choose_output_path() -> Path:
    """Prefer /output/entry.png, falling back beside this file.

    The grading harness expects the picture under /output. When that
    directory cannot be created or written (for example a plain local
    checkout on a read-only root filesystem), writing next to main.py
    still produces the picture instead of failing outright.
    """
    try:
        DEFAULT_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        probe = DEFAULT_OUTPUT.parent / ".entry-write-probe"
        probe.write_bytes(b"")
        probe.unlink()
    except OSError:
        return Path(__file__).resolve().parent / "output" / "entry.png"
    return DEFAULT_OUTPUT


def write_atomically(destination: Path, data: bytes) -> None:
    """Write data to destination via a temporary sibling file.

    Writing to a temporary name first and then renaming means a reader
    never sees a half-written picture if the process is interrupted.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".tmp")
    with open(temporary, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, destination)


def main() -> int:
    source = shipped_image_path()
    try:
        data = source.read_bytes()
    except OSError as error:
        print(f"cannot read shipped image {source}: {error}", file=sys.stderr)
        return 1
    try:
        validate_image(data)
    except ValueError as error:
        print(f"shipped image failed validation: {error}", file=sys.stderr)
        return 1
    destination = choose_output_path()
    write_atomically(destination, data)
    print(f"wrote {destination} ({len(data)} bytes, "
          f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT} PNG)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
