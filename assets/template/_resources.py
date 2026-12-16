"""Pinned, checksummed data for manuscripts that need more than the small fonts."""
import hashlib
import io
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

# Noto Serif CJK 2.003. The OFL is included in fonts/.
NOTO = ("https://raw.githubusercontent.com/notofonts/noto-cjk/"
        "9b0f1436e455d902de067a2501422e5dc71ad16b/Serif/OTF/SimplifiedChinese/")
FONTS = {
    "Regular": "2a2eae2628df83556c54018c41e20fa532c1b862c5256ae8b3f23feb918d12ca",
    "Bold": "8af07d4b6c2e82bcc72a30e066eaf295f11b9424f4aad2eaa9fe0e9c3b38fc73",
}


def _cache():
    default = Path.home() / ("Library/Caches" if sys.platform == "darwin" else ".cache")
    return Path(os.getenv("XDG_CACHE_HOME") or default) / "typeset-academic-pdf"


def _fetch(url, digest, *, member=None, archive_digest=None):
    name = member or url.rsplit("/", 1)[1]
    target = _cache() / digest / name
    if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {name} to {_cache()}", file=sys.stderr)
    with urlopen(url, timeout=60) as response:
        data = response.read(32 * 1024 * 1024)
    if member:
        if hashlib.sha256(data).hexdigest() != archive_digest:
            raise RuntimeError("Checksum mismatch for ICU archive")
        with ZipFile(io.BytesIO(data)) as archive:
            data = archive.read(member)
    if hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError(f"Checksum mismatch for {name}")
    with TemporaryDirectory(dir=target.parent) as staging:
        path = Path(staging) / name
        path.write_bytes(data)
        path.replace(target)
    return target


def full_font(weight):
    return _fetch(NOTO + f"NotoSerifCJKsc-{weight}.otf", FONTS[weight])


def icu_data():
    # The static Linux ARM64 Tectonic 0.17.0 binary links ICU 71 without its data.
    return _fetch(
        "https://github.com/unicode-org/icu/releases/download/release-71-1/icu4c-71_1-data-bin-l.zip",
        "6004585bc68ed500d94061d83380c1dd24dbd2d182ae7950c88172624dbe985d",
        member="icudt71l.dat",
        archive_digest="a55588cb4064202b2d840e66c6147d48940795e30d9da11c1a5fc068b8b9a993",
    ).parent
