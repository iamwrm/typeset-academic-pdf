"""A private record per output, with no copy of the PDF or source document."""
import json
import os
from contextlib import suppress
from hashlib import sha256
from pathlib import Path

from .template._resources import cache_dir, publish
from .template.build import engine

AUX = ("main.aux", "main.out", "main.toc")


def digest(data):
    return sha256(data).hexdigest()


class BuildCache:
    def __init__(self, source, target, files, fonts, version):
        self.path = cache_dir() / "builds" / digest(os.fsencode(target.resolve()))
        binary = engine()
        info = binary.stat()
        env = [os.getenv(k) for k in ("SOURCE_DATE_EPOCH", "ICU_DATA", "TECTONIC_CACHE_DIR",
                                     "FONTCONFIG_FILE", "FONTCONFIG_PATH", "LANG", "LC_ALL", "TZ")]
        resources = [(p.name, digest(p.read_bytes())) for p in sorted(fonts.iterdir()) if p.is_file()]
        prefix = files[Path("main.tex")].partition(br"\begin{document}")[0]
        context = (version, source, binary, info.st_size, info.st_mtime_ns, info.st_ctime_ns,
                   env, resources, digest(prefix), digest(files[Path("layout.tex")]))
        self.context = digest(repr(context).encode())
        self.inputs = digest(repr(sorted((str(p), digest(b)) for p, b in files.items())).encode())
        self.saved = {}
        # Ignore absent, corrupt or out-of-date records, including an externally replaced PDF.
        with suppress(OSError, ValueError):
            checksum, data = self.path.read_bytes().split(b"\n", 1)
            if digest(data).encode() == checksum:
                state = json.loads(data)
                if (isinstance(state, dict) and state.get("context") == self.context
                        and state.get("pdf") == digest(target.read_bytes())):
                    self.saved = state
        self.hit = self.saved.get("inputs") == self.inputs

    def restore(self, root):
        paths = [root / n for n in AUX if isinstance(self.saved.get(n), str) and not (root / n).exists()]
        for path in paths:
            path.write_bytes(self.saved[path.name].encode())
        return paths

    def save(self, folder, pdf):
        with suppress(OSError, UnicodeError):
            state = {n: (folder / n).read_bytes().decode() for n in AUX if (folder / n).is_file()}
            state.update(inputs=self.inputs, pdf=digest(pdf), context=self.context)
            data = json.dumps(state, ensure_ascii=False).encode()
            publish(self.path, digest(data).encode() + b"\n" + data)
