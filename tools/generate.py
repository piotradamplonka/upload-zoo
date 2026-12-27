"""Build the shareable corpus, visual references, JSON manifest and ZIP."""

import hashlib
import io
import json
import zipfile
from pathlib import Path

from animals import animal
from PIL import Image, ImageDraw, ImageOps, PngImagePlugin

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs"
MIB = 1024**2
T = Image.Transpose
GOLD, SKY, PINK, MINT, PURPLE = "#ffda73", "#a9ddff", "#ffb8ae", "#98e8c1", "#d4c2ff"
cases = []


def encode(image, fmt="PNG", **kwargs):
    output = io.BytesIO()
    image.save(output, fmt, **kwargs)
    return output.getvalue()


def add(key, category, title, check, expected, data, *, path=None, **extra):
    if isinstance(data, Image.Image):
        data = encode(data)
    with Image.open(io.BytesIO(data)) as im:
        fmt = im.format
        ext = "jpg" if fmt == "JPEG" else fmt.lower()
        path = "fixtures/" + (path or f"{category}/{key}.{ext}")
        target = OUT / path
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(data)
        display = ImageOps.exif_transpose(im)
        # References are static, upright PNGs. Never load a padded original for a thumbnail.
        preview = f"previews/{key}.png"
        (OUT / preview).write_bytes(encode(display.convert("RGBA")))
        cases.append(
            {
                "id": key,
                "category": category,
                "title": title,
                "check": check,
                "expected": expected,
                "path": path,
                "preview": preview,
                "format": fmt,
                "mime": Image.MIME[fmt],
                "mode": im.mode,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "width": im.width,
                "height": im.height,
                "displayWidth": display.width,
                "displayHeight": display.height,
                "frames": getattr(im, "n_frames", 1),
                **extra,
            }
        )


def orientations():
    ref = animal("tiger", GOLD)
    draw = ImageDraw.Draw(ref)
    for x, y, color in [
        (24, 24, "#ec373d"),
        (456, 24, "#2966d8"),
        (24, 296, "#1a914e"),
        (456, 296, "#822aac"),
    ]:
        draw.rectangle((x - 9, y - 9, x + 9, y + 9), color)
    # Store the inverse transform so every decoder should display the same tiger.
    transforms = [
        (
            None,
            "Upright control",
            "Some importers rotate every tagged file, even orientation 1.",
        ),
        (
            T.FLIP_LEFT_RIGHT,
            "Mirror horizontal",
            "A rotation-only decoder can reverse left and right.",
        ),
        (
            T.ROTATE_180,
            "Rotate 180°",
            "Stripping metadata before rotating leaves this tiger upside down.",
        ),
        (
            T.FLIP_TOP_BOTTOM,
            "Mirror vertical",
            "A vertical reflection can be mistaken for a half turn.",
        ),
        (
            T.TRANSPOSE,
            "Transpose",
            "Swapping dimensions alone misses a diagonal reflection.",
        ),
        (
            T.ROTATE_90,
            "Rotate 90° CW",
            "A phone photo can turn sideways when a thumbnailer ignores EXIF.",
        ),
        (
            T.TRANSVERSE,
            "Transverse",
            "A rotation-only fix leaves a mirrored thumbnail across the opposite diagonal.",
        ),
        (
            T.ROTATE_270,
            "Rotate 90° CCW",
            "Applying the wrong quarter turn leaves the preview upside down.",
        ),
    ]
    for n, (inverse, label, check) in enumerate(transforms, start=1):
        stored = ref.transpose(inverse) if inverse is not None else ref
        exif = Image.Exif()
        exif[274] = n
        raw = f"previews/exif-{n}-stored.png"
        (OUT / raw).write_bytes(encode(stored))
        add(
            f"exif-{n}",
            "orientation",
            f"EXIF {n} · {label}",
            check,
            "The tiger is upright at 480 × 320. Red is top left, blue top right, green bottom left and purple bottom right.",
            encode(stored, "JPEG", quality=94, subsampling=0, exif=exif),
            orientation=n,
            storedPreview=raw,
        )


def colors():
    add(
        "transparent",
        "color",
        "Transparent PNG",
        "Flattening a cutout can add a black or white rectangle.",
        "The frog is opaque. The background shows through around it.",
        animal("frog", None),
    )
    # Pillow's default conversion puts the entire outline in CMY. Use K alone
    # for the dark pixels so a dropped black channel erases the rabbit's eyes.
    rabbit = animal("rabbit", PURPLE).convert("CMYK")
    outline = rabbit.getchannel("C").point(lambda x: 255 if x > 200 else 0)
    rabbit.paste((0, 0, 0, 225), mask=outline)
    add(
        "cmyk",
        "color",
        "CMYK JPEG",
        "Treating four print channels as RGBA can invert colors or lose the black channel.",
        "A white rabbit with dark eyes and outlines sits on lavender. Its outlines use black ink alone. This sample has no ICC profile.",
        encode(rabbit, "JPEG", quality=95),
    )
    bee = animal("bee", None)
    bee.putalpha(bee.getchannel("A").point(lambda x: 128 if x else 0))
    add(
        "half-alpha",
        "color",
        "50% opacity",
        "A binary opacity mask loses intermediate alpha values.",
        "The background is fully transparent. Every bee pixel has alpha 128 out of 255.",
        bee,
    )
    indexed = animal("whale", None).quantize(colors=16)
    add(
        "indexed",
        "color",
        "Indexed transparency",
        "Checking only for an alpha channel misses transparency in a PNG palette.",
        "The blue whale keeps its transparent surround after palette expansion.",
        indexed,
    )
    add(
        "grayscale",
        "color",
        "Grayscale JPEG",
        "A single-channel input can break a pipeline that assumes three channels.",
        "A monochrome bear appears without a color cast.",
        encode(animal("bear", SKY).convert("L"), "JPEG", quality=94),
    )
    ramp = Image.new("I;16", (512, 320))
    ramp.putdata([round(x * 65535 / 511) for x in range(512)] * 320)
    add(
        "gray-16",
        "color",
        "16-bit gradient",
        "Clamping 16-bit samples to 255 blows out most of the image.",
        "The ramp runs from black to white across 512 distinct source values.",
        ramp,
        bitDepth=16,
    )
    with Image.open(OUT / cases[-1]["path"]) as im:
        (OUT / cases[-1]["preview"]).write_bytes(
            encode(im.convert("I").point(lambda v: v / 257).convert("L"))
        )


def sizes():
    penguin = animal("penguin", SKY)
    base = len(encode(penguin))
    for delta, key, title, result in [
        (
            -1,
            "below-1mib",
            "1 MiB − 1 byte",
            "Accept the file under both inclusive and exclusive limits.",
        ),
        (
            0,
            "exact-1mib",
            "Exactly 1 MiB",
            "Accept the file for a ≤ 1 MiB limit. Reject it for a strict < 1 MiB limit.",
        ),
        (
            1,
            "above-1mib",
            "1 MiB + 1 byte",
            "Reject the file for either limit. Rounding to 1 MiB would let it through.",
        ),
    ]:
        info = PngImagePlugin.PngInfo()
        # A private ancillary chunk has 12 bytes of framing including its CRC.
        info.add(b"fiXt", bytes(MIB + delta - base - 12))
        data = encode(penguin, pnginfo=info)
        assert len(data) == MIB + delta
        add(
            key,
            "size",
            title,
            "Check the original file length before re-encoding. A private PNG chunk pads this file to the boundary.",
            result,
            data,
            limitBytes=MIB,
            deltaBytes=delta,
        )


def dimensions():
    add(
        "one-pixel",
        "dimensions",
        "Single pixel",
        "Small thumbnails can round down to zero on resize.",
        "The image decodes to one opaque orange pixel.",
        Image.new("RGB", (1, 1), "#ff8827"),
    )
    for w, h, key in [(1, 10000, "tall"), (10000, 1, "wide")]:
        strip = Image.new("RGB", (w, h))
        draw = ImageDraw.Draw(strip)
        for i, color in enumerate([GOLD, PINK, SKY, MINT, PURPLE]):
            start, end = i * 2000, (i + 1) * 2000 - 1
            draw.line((0, start, 0, end) if w == 1 else (start, 0, end, 0), fill=color)
        add(
            key,
            "dimensions",
            f"{w:,} × {h:,} strip",
            "Extreme scaling can round the short side of a thumbnail down to zero.",
            "Five bands run from gold to lavender. Keep the short side at least one pixel or reject the aspect ratio explicitly.",
            strip,
        )
    add(
        "odd",
        "dimensions",
        "Odd dimensions",
        "Integer division can shift a center crop by a pixel.",
        "The source stays 301 × 199 until intentionally resized or cropped.",
        animal("bear", PINK, (301, 199)),
    )
    add(
        "panorama",
        "dimensions",
        "12∶1 panorama",
        "A cover crop can hide the subject near the edge.",
        "The full image shows a whale on the right. A centered square crop removes it.",
        animal("whale", MINT, (2400, 200), offset=(980, 0)),
    )


def names():
    for key, title, path, sprite, bg, check in [
        (
            "accents",
            "Polish characters",
            "żółw-łąka.png",
            "frog",
            MINT,
            "ASCII-only conversion can silently discard letters.",
        ),
        (
            "rtl",
            "Right-to-left script",
            "أرنب.png",
            "rabbit",
            PINK,
            "A right-to-left basename can move punctuation in a filename label.",
        ),
        (
            "emoji",
            "Emoji filename",
            "🐝-bee.png",
            "bee",
            SKY,
            "A four-byte UTF-8 character can disappear during storage.",
        ),
        (
            "url-name",
            "Spaces, # and +",
            "bear #1 + cub.png",
            "bear",
            GOLD,
            "A raw hash starts a URL fragment and a plus may decode as a space.",
        ),
        (
            "duplicate-a",
            "Same name · A",
            "a/avatar.png",
            "rabbit",
            PURPLE,
            "Two uploads share a basename. Saving by filename alone can overwrite the rabbit.",
        ),
        (
            "duplicate-b",
            "Same name · B",
            "b/avatar.png",
            "tiger",
            SKY,
            "A cache keyed by basename may show the rabbit for both uploads.",
        ),
    ]:
        expected = (
            "Upload both avatar.png files. Retrieve the rabbit and tiger separately by their distinct IDs."
            if "/" in path
            else f"Preserve “{path}” as the display name and retrieve the original {sprite} by its storage key."
        )
        add(
            key,
            "filenames",
            title,
            check,
            expected,
            animal(sprite, bg),
            path="filenames/" + path,
        )


def animation():
    for fmt, sprite, bg in [("GIF", "crab", PINK), ("WEBP", "bee", PURPLE)]:
        frames = [
            animal(sprite, bg, offset=(dx, dy))
            for dx, dy in [(0, 0), (24, -18), (0, 0), (-24, 18)]
        ]
        data = encode(
            frames[0],
            fmt,
            save_all=True,
            append_images=frames[1:],
            duration=200,
            loop=0,
            **({"lossless": True} if fmt == "WEBP" else {}),
        )
        add(
            "animated-" + fmt.lower(),
            "animation",
            "Animated " + ("WebP" if fmt == "WEBP" else fmt),
            "A first-frame thumbnail can hide the loss of animation on export.",
            f"The {sprite} moves through four frames at 200 ms per frame and loops forever. The static preview shows frame one.",
            data,
            frameDurationMs=200,
            loop=0,
        )


def build():
    cases.clear()
    (OUT / "previews").mkdir(exist_ok=True)
    for group in [orientations, colors, sizes, dimensions, names, animation]:
        group()
    first = [
        "exif-6",
        "transparent",
        "exact-1mib",
        "animated-gif",
        "cmyk",
        "emoji",
        "odd",
        "indexed",
        "animated-webp",
        "half-alpha",
        "accents",
        "rtl",
        "grayscale",
        "url-name",
        "duplicate-a",
        "duplicate-b",
    ]
    cases.sort(key=lambda c: first.index(c["id"]) if c["id"] in first else len(first))
    version = json.loads((ROOT / "package.json").read_text())["version"]
    manifest = {"version": version, "license": "CC0-1.0", "fixtures": cases}
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    (OUT / "SHA256SUMS").write_text(
        "".join(f"{case['sha256']}  {case['path']}\n" for case in cases),
        encoding="utf-8",
        newline="\n",
    )
    members = ["manifest.json", "fixtures/LICENSE.txt", "SHA256SUMS"]
    for case in cases:
        members.extend(
            case[k] for k in ("path", "preview", "storedPreview") if k in case
        )
    with zipfile.ZipFile(OUT / "upload-zoo.zip", "w") as archive:
        for path in sorted(members):
            entry = zipfile.ZipInfo(path, date_time=(2026, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, (OUT / path).read_bytes())
    print(f"Built {len(cases)} fixtures in {OUT}")


if __name__ == "__main__":
    build()
