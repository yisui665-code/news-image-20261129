#!/usr/bin/env python3
"""Entrypoint for make.fun news-image-20261129: copies entry.png byte-for-byte."""

import os

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_IMAGE_BYTES = 1_048_576


def main() -> int:
    bot_dir = os.path.dirname(os.path.abspath(__file__))
    src_path = os.path.join(bot_dir, "entry.png")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"

    with open(src_path, "rb") as src_file:
        payload = src_file.read()

    if not payload.startswith(PNG_SIGNATURE) or len(payload) > MAX_IMAGE_BYTES:
        raise RuntimeError("Invalid entry.png payload")

    if not os.path.isdir(out_dir):
        os.makedirs(out_dir, exist_ok=True)

    dst_path = os.path.join(out_dir, "entry.png")
    with open(dst_path, "wb") as dst_file:
        dst_file.write(payload)
    os.chmod(dst_path, 0o644)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
