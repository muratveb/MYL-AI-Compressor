"""Standalone GPL-2.0-only HEIC decoding utility.

The desktop application exchanges image files with this independent program.
"""
# SPDX-License-Identifier: GPL-2.0-only

import argparse
from pathlib import Path

from PIL import Image, ImageOps
from pillow_heif import register_heif_opener


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    register_heif_opener(thumbnails=False, depth_images=False, aux_images=False, decode_threads=1)
    with Image.open(args.source, formats=["HEIF"]) as opened:
        for index in range(getattr(opened, "n_frames", 1)):
            opened.seek(index)
            if opened.width * opened.height > 30_000_000:
                parser.exit(1, "The image exceeds the 30 megapixel conversion limit.\n")
            frame = ImageOps.exif_transpose(opened)
            frame.save(args.output / f"{index + 1:08}.png", compress_level=1)


if __name__ == "__main__":
    main()
