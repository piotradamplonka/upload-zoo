# Upload Zoo

[![Upload Zoo — Test files for tricky uploads. A tiger, giraffe and toucan peek out of a yellow folder.](docs/assets/social.png)](https://piotradamplonka.github.io/upload-zoo/)

**[Browse the gallery](https://piotradamplonka.github.io/upload-zoo/) · [Download all 30 files](https://piotradamplonka.github.io/upload-zoo/upload-zoo.zip) · [Open the JSON manifest](https://piotradamplonka.github.io/upload-zoo/manifest.json) · [Run the examples](#run-the-tests)**

Upload Zoo is a small collection of synthetic images for testing upload forms, validators and image processors. Each original comes with a static reference image, an expected outcome and a SHA-256 checksum. Copy the fixtures into your own test suite under [CC0](docs/fixtures/LICENSE.txt).

Start with [EXIF 6](https://piotradamplonka.github.io/upload-zoo/#exif-6). The JPEG stores **320 × 480** pixels. A viewer that applies orientation once shows a **480 × 320** upright tiger with red in the top left. The colored corners catch mirrored results even when the dimensions look right.

## Get the files

Download the [ZIP](https://piotradamplonka.github.io/upload-zoo/upload-zoo.zip) (450 KiB) and extract it, or run these commands in a POSIX shell.

```sh
curl -fLO https://piotradamplonka.github.io/upload-zoo/upload-zoo.zip
unzip upload-zoo.zip -d upload-zoo-data
cd upload-zoo-data
```

To verify all originals, run `sha256sum -c SHA256SUMS` on Linux or `shasum -a 256 -c SHA256SUMS` on macOS. Use a UTF-8 capable extractor and keep the directory structure intact.

Upload a single file to your local endpoint. Adjust the URL and form field for your app.

```sh
curl -F 'file=@fixtures/size/exact-1mib.png' http://localhost:3000/upload
```

Use originals from `fixtures/` in tests. Files in `previews/` are visual references. Saving a preview from the gallery can discard the very metadata or padding you want to test.

## What's in the zoo?

| Group | Files | What to check |
| --- | ---: | --- |
| [EXIF orientation](https://piotradamplonka.github.io/upload-zoo/#exif-6) | 8 | All eight orientation tags, including both diagonal reflections. The four corner markers must land in the same positions. |
| [Color & alpha](https://piotradamplonka.github.io/upload-zoo/#indexed) | 6 | CMYK and grayscale JPEG, transparent RGBA, half opacity, indexed transparency and a 16-bit grayscale ramp. |
| [File size](https://piotradamplonka.github.io/upload-zoo/#exact-1mib) | 3 | Identical decoded pixels at 1,048,575, 1,048,576 and 1,048,577 bytes. |
| [Dimensions](https://piotradamplonka.github.io/upload-zoo/#tall) | 5 | One pixel, two 10,000-pixel strips, odd dimensions and a panorama with an off-center subject. |
| [Filenames](https://piotradamplonka.github.io/upload-zoo/#url-name) | 6 | Accents, Arabic script, emoji, spaces and URL punctuation, plus two different images named `avatar.png`. |
| [Animation](https://piotradamplonka.github.io/upload-zoo/#animated-webp) | 2 | Four-frame GIF and WebP with a 200 ms delay per frame and infinite looping. |

The size cases use a private ancillary PNG chunk (`fiXt`). Measure the **file part** before any re-encoding. An entire multipart request also includes headers and boundaries. A decimal 1 MB limit is 1,000,000 bytes, so it rejects all three samples.

All originals are valid images. The expected results describe a particular behavior to test. If your product deliberately flattens animations or rejects extreme aspect ratios, assert that policy explicitly.

## Use in a test

These examples assume your working directory is the extracted ZIP or this repository's `docs/` directory.

### Playwright

```js
// Inside a test after opening your upload form
await page.locator('input[type=file]').setInputFiles('fixtures/orientation/exif-6.jpg');
const preview = page.getByRole('img', { name: 'Upload preview' });
await expect(preview).toHaveJSProperty('naturalWidth', 480);
await expect(preview).toHaveJSProperty('naturalHeight', 320);
```

Adapt the locators to your app. For mirrored images, add [corner-color assertions](tests/test_corpus.py) to your image-processing tests. For an API-only example, [upload.spec.js](examples/upload.spec.js) sends every file to a local multipart receiver and checks the name, MIME type, length, checksum and inclusive 1 MiB policy.

**Testing duplicate names?** Extract the ZIP so the browser cannot rename the second download. Select `fixtures/filenames/a/avatar.png` and `fixtures/filenames/b/avatar.png` together. The final Playwright test submits them in one request and verifies two different hashes under the same name.

### Python and Pillow

```python
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageOps

cases = json.loads(Path("manifest.json").read_text(encoding="utf-8"))["fixtures"]
case = next(c for c in cases if c["id"] == "exif-6")
path = Path(case["path"])
assert hashlib.sha256(path.read_bytes()).hexdigest() == case["sha256"]

with Image.open(path) as source:
    assert source.size == (case["width"], case["height"])
    result = ImageOps.exif_transpose(source)
    assert result.size == (case["displayWidth"], case["displayHeight"])
```

[The pytest example](examples/test_images.py) also compares first-frame pixels with the references.

### Manifest

The [manifest](docs/manifest.json) has a version, license and `fixtures` array. Use each entry's stable `id` in parameterized tests. Paths are relative to the manifest. When building URLs, encode each path segment separately so a literal `#` stays in the filename.

| Fields | Meaning |
| --- | --- |
| `id`, `category`, `title`, `check`, `expected` | Case identity, possible bug and expected result |
| `path`, `bytes`, `sha256`, `format`, `mime`, `mode` | Original file properties and Pillow color mode |
| `width`, `height`, `displayWidth`, `displayHeight` | Stored and orientation-corrected dimensions |
| `preview`, `storedPreview` | Static first-frame reference and optional pre-orientation illustration |
| `frames`, `frameDurationMs`, `loop` | Frame count and, for animations, delay and loop count (0 means infinite) |
| `orientation`, `bitDepth`, `limitBytes`, `deltaBytes` | Case-specific EXIF, sample depth or size boundary details |

The gallery tracks the latest version. For reproducible CI, vendor the files with their manifest or pin a Git commit.

## Run the tests

From the repository root, use Python 3.13 in a virtual environment and Node.js 22.

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
npm ci
npm test
```

The Playwright tests only use the request API and a loopback server. They require no browser downloads. To serve the gallery locally, run `python -m http.server 8000 --bind 127.0.0.1 --directory docs` and open [localhost](http://127.0.0.1:8000/).

## Contribute a fixture

[Suggest a case](https://github.com/piotradamplonka/upload-zoo/issues/new) with a concrete failure, a minimal input and an observable expected result. Please keep inputs synthetic, small and free of personal data.

To add a case, edit [the generator](tools/generate.py), add an independent check in [tests](tests/test_corpus.py) and run `python tools/generate.py`. Commit the originals, previews, manifest and ZIP together. Codec versions can change encoded bytes, so review any unrelated checksum changes before committing.

## License and credits

The code and documentation use the [MIT license](LICENSE). The synthetic images, previews and manifest are [CC0 1.0](docs/fixtures/LICENSE.txt). The gallery uses locally hosted [Bricolage Grotesque](docs/assets/bricolage-grotesque-LICENSE.txt) and [DM Sans](docs/assets/dm-sans-LICENSE.txt) under the SIL Open Font License. The AI-generated folder illustration belongs to the site artwork and is separate from the fixture set.
