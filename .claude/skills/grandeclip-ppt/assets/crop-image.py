#!/usr/bin/env python3
"""
Center-crop an image to a target aspect ratio (w/h).

Usage:
    python3 crop-image.py <input_path> <output_path> <target_aspect>

Example:
    python3 crop-image.py photo.jpg photo-cropped.jpg 1.424

If the input is already within 0.5% of the target aspect, it is re-saved
unchanged (copied) so callers can treat the output path uniformly.
"""

import sys
from PIL import Image

TOLERANCE = 0.005  # 0.5% — looks identical to the eye


def center_crop_to_aspect(img: Image.Image, target_aspect: float) -> Image.Image:
    w, h = img.size
    current = w / h
    if abs(current - target_aspect) < TOLERANCE:
        return img
    if current > target_aspect:
        # Too wide — trim sides.
        new_w = int(round(h * target_aspect))
        left = (w - new_w) // 2
        return img.crop((left, 0, left + new_w, h))
    else:
        # Too tall — trim top and bottom.
        new_h = int(round(w / target_aspect))
        top = (h - new_h) // 2
        return img.crop((0, top, w, top + new_h))


def main() -> int:
    if len(sys.argv) != 4:
        print("Usage: crop-image.py <input> <output> <target_aspect>", file=sys.stderr)
        return 2
    in_path, out_path, aspect_s = sys.argv[1], sys.argv[2], sys.argv[3]
    target = float(aspect_s)
    img = Image.open(in_path)
    # Normalize mode so JPEG saves work for PNGs with alpha.
    if img.mode in ("RGBA", "P") and out_path.lower().endswith((".jpg", ".jpeg")):
        img = img.convert("RGB")
    cropped = center_crop_to_aspect(img, target)
    # Preserve reasonable JPEG quality.
    save_kwargs = {}
    ext = out_path.lower().rsplit(".", 1)[-1]
    if ext in ("jpg", "jpeg"):
        save_kwargs = {"quality": 90, "optimize": True}
    cropped.save(out_path, **save_kwargs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
