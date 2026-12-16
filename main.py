#!/usr/bin/env python3
"""Sofa Fluff Denial entrypoint.

Copies the pre-rendered entry.png that ships beside this file into the
output directory and verifies it before finishing: exact byte size cap,
PNG signature, IHDR dimensions of 1024x1024, and the recorded SHA-256.
Standard library only, so it runs in a bare grader sandbox.
"""

import hashlib
import os
import struct
import sys
from pathlib import Path

EXPECTED_SHA256 = "6cc1fd1925633249d494c92108ba711f8ab9e2cb2ca63a3317fc1e0075e5a111"
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1048576
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def fail(message):
    print(f"sofa-fluff-denial: {message}", file=sys.stderr)
    return 1


def inspect_png(data):
    """Return (width, height) from the IHDR chunk, or raise ValueError."""
    if len(data) < 33 or not data.startswith(PNG_SIGNATURE):
        raise ValueError("file does not start with a PNG signature")
    ihdr_length = struct.unpack(">I", data[8:12])[0]
    if data[12:16] != b"IHDR" or ihdr_length < 13:
        raise ValueError("first PNG chunk is not a valid IHDR")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def choose_output_dir(argv):
    if len(argv) > 1 and argv[1]:
        return Path(argv[1])
    from_env = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if from_env:
        return Path(from_env)
    return Path("/output")


def main(argv):
    source = Path(__file__).resolve().parent / "entry.png"
    if not source.is_file():
        return fail(f"missing bundled image: {source}")
    data = source.read_bytes()
    if len(data) > MAX_BYTES:
        return fail(f"entry.png is {len(data)} bytes, over the {MAX_BYTES} cap")
    try:
        width, height = inspect_png(data)
    except ValueError as error:
        return fail(str(error))
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        return fail(f"entry.png is {width}x{height}, expected 1024x1024")
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        return fail(f"entry.png sha256 {digest} does not match the recorded image")

    output_dir = choose_output_dir(argv)
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / "entry.png"
    staging = output_dir / ".entry.png.tmp"
    try:
        staging.write_bytes(data)
        os.replace(staging, destination)
    finally:
        if staging.exists():
            staging.unlink()
    written = destination.read_bytes()
    if hashlib.sha256(written).hexdigest() != EXPECTED_SHA256:
        return fail("written entry.png does not match the bundled image")
    print(f"wrote {destination} ({len(data)} bytes, {width}x{height}, sha256 {digest})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
