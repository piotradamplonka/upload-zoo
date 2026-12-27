"""Run with python -m pytest examples. Replace normalize with your image pipeline."""

import json
from pathlib import Path

import pytest
from PIL import Image, ImageChops, ImageOps

ROOT = Path(__file__).resolve().parents[1] / "docs"
CASES = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))["fixtures"]


def normalize(image):
    if image.mode == "I;16":
        return image.convert("I").point(lambda x: x / 257).convert("L").convert("RGBA")
    return ImageOps.exif_transpose(image).convert("RGBA")


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_first_frame(case):
    with (
        Image.open(ROOT / case["path"]) as original,
        Image.open(ROOT / case["preview"]) as preview,
    ):
        actual = normalize(original)
        assert actual.size == (case["displayWidth"], case["displayHeight"])
        diff = ImageChops.difference(actual, preview.convert("RGBA"))
        # JPEG decoding can vary slightly across platforms.
        tolerance = 3 if case["format"] == "JPEG" else 0
        assert all(high <= tolerance for low, high in diff.getextrema())
