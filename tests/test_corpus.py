"""Invariants independent of the manifest generator."""

import hashlib
import json
import unicodedata
import zipfile
from pathlib import Path

import pytest
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1] / "docs"
manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
cases = {c["id"]: c for c in manifest["fixtures"]}


def load(key):
    return Image.open(ROOT / cases[key]["path"])


def test_distribution():
    assert len(cases) == len(manifest["fixtures"]) == 30
    assert (
        manifest["version"]
        == json.loads((ROOT.parent / "package.json").read_text())["version"]
    )
    paths = {c["path"] for c in cases.values()}
    assert len(paths) == len(cases)
    assert paths | {"fixtures/LICENSE.txt"} == {
        unicodedata.normalize("NFC", p.relative_to(ROOT).as_posix())
        for p in (ROOT / "fixtures").rglob("*")
        if p.is_file()
    }
    refs = {
        c[k] for c in cases.values() for k in ("preview", "storedPreview") if k in c
    }
    with zipfile.ZipFile(ROOT / "upload-zoo.zip") as archive:
        assert sorted(archive.namelist()) == sorted(
            paths | refs | {"manifest.json", "fixtures/LICENSE.txt", "SHA256SUMS"}
        )
        for path in archive.namelist():
            assert archive.read(path) == (ROOT / path).read_bytes()


def test_checksums():
    lines = (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    assert sorted(lines) == sorted(
        f"{case['sha256']}  {case['path']}" for case in cases.values()
    )


def test_gallery_release():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    app = (ROOT / "app.js").read_text(encoding="utf-8")
    version = manifest["version"]
    for path in ["styles.css", "app.js", "manifest.json", "upload-zoo.zip"]:
        assert f'"{path}?v={version}"' in html
    assert f"search.js?v={version}" in app
    size = round((ROOT / "upload-zoo.zip").stat().st_size / 1024)
    assert f"ZIP · {size} KiB" in html


@pytest.mark.parametrize("key", cases)
def test_manifest(key):
    case = cases[key]
    data = (ROOT / case["path"]).read_bytes()
    assert len(data) == case["bytes"]
    assert hashlib.sha256(data).hexdigest() == case["sha256"]
    with load(key) as im:
        im.load()
        assert im.size == (case["width"], case["height"])
        assert im.format == case["format"]
        assert Image.MIME[im.format] == case["mime"]
        assert im.mode == case["mode"]
        assert getattr(im, "n_frames", 1) == case["frames"]


@pytest.mark.parametrize("tag", range(1, 9))
def test_exif(tag):
    with load(f"exif-{tag}") as im:
        assert im.getexif()[274] == cases[f"exif-{tag}"]["orientation"] == tag
        assert im.size == ((480, 320) if tag < 5 else (320, 480))
        with Image.open(ROOT / cases[f"exif-{tag}"]["storedPreview"]) as stored:
            assert stored.size == im.size
            for x, y in [
                (24, 24),
                (24, im.height - 25),
                (im.width - 25, 24),
                (im.width - 25, im.height - 25),
            ]:
                assert im.getpixel((x, y)) == pytest.approx(
                    stored.getpixel((x, y)), abs=5
                )
        img = ImageOps.exif_transpose(im)
        assert img.size == (480, 320)
        for point, expected in {
            (24, 24): (236, 55, 61),
            (456, 24): (41, 102, 216),
            (24, 296): (26, 145, 78),
            (456, 296): (130, 42, 172),
        }.items():
            assert img.getpixel(point) == pytest.approx(expected, abs=5)


def test_size_boundary():
    pixels = set()
    for delta, key in enumerate(["below-1mib", "exact-1mib", "above-1mib"], start=-1):
        assert (ROOT / cases[key]["path"]).stat().st_size == 1048576 + delta
        assert cases[key]["limitBytes"] == 1048576
        assert cases[key]["deltaBytes"] == delta
        with load(key) as im:
            pixels.add(im.tobytes())
    assert len(pixels) == 1


def test_color():
    for key, mode, alpha in [
        ("transparent", "RGBA", {0, 255}),
        ("half-alpha", "RGBA", {0, 128}),
        ("indexed", "P", {0, 255}),
    ]:
        with load(key) as im:
            assert im.mode == mode
            assert set(im.convert("RGBA").getchannel("A").tobytes()) == alpha
    with load("gray-16") as im:
        assert cases["gray-16"]["bitDepth"] == 16
        assert im.mode == "I;16" and im.getextrema() == (0, 65535)
        assert len(im.convert("I").getcolors(512)) == 512
    with load("cmyk") as im:
        assert im.mode == "CMYK"
        low, high = im.getchannel("K").getextrema()
        assert low == 0 and high >= 220
        assert im.getpixel((190, 170))[3] >= 210
    with load("grayscale") as im:
        assert im.mode == "L"


@pytest.mark.parametrize("key", ["animated-gif", "animated-webp"])
def test_animation(key):
    with load(key) as im:
        assert im.n_frames == 4 and im.info["loop"] == cases[key]["loop"] == 0
        previous = None
        for n in range(4):
            im.seek(n)
            pixels = im.convert("RGB").tobytes()
            assert pixels != previous
            assert im.info["duration"] == cases[key]["frameDurationMs"] == 200
            previous = pixels


def test_dimensions():
    for key, size in {
        "one-pixel": (1, 1),
        "tall": (1, 10000),
        "wide": (10000, 1),
        "odd": (301, 199),
        "panorama": (2400, 200),
    }.items():
        with load(key) as im:
            assert im.size == size


def test_duplicate_basenames():
    a, b = cases["duplicate-a"], cases["duplicate-b"]
    assert Path(a["path"]).name == Path(b["path"]).name == "avatar.png"
    assert a["sha256"] != b["sha256"]
