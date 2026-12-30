"""Zip the extension for the Chrome Web Store and GitHub releases."""

import json
import pathlib
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
version = json.loads(
    (ROOT / "extension" / "manifest.json").read_text(encoding="utf-8")
)["version"]
out = ROOT / "dist" / f"stereo2surround-{version}.zip"
out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted((ROOT / "extension").rglob("*")):
        if f.is_file():
            z.write(f, f.relative_to(ROOT / "extension"))
print(out)
