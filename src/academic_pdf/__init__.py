"""Typeset a manuscript without installing project files alongside it."""
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from . import template
from ._cache import BuildCache
from .template._resources import full_font, publish
from .template.build import MissingGlyph, compile_tex

__version__ = "0.3.0"
TEMPLATE = Path(template.__file__).parent
MAIN = Path("main.tex")


def _source(path):
    path = Path(path).absolute()
    if path.suffix.lower() not in {".tex", ".md"}:
        raise ValueError("Expected a .tex or .md manuscript")
    return path


def init_source(source):
    """Create a starter without overwriting an existing manuscript."""
    path = _source(source)
    starter = TEMPLATE / ("memo.md" if path.suffix.lower() == ".md" else MAIN)
    with path.open("xb") as new:
        new.write(starter.read_bytes())
    return path


def _inputs(source, include):
    """Hash and compile the same bytes, even when an editor saves mid-build."""
    if not source.is_file():
        raise FileNotFoundError(f"Missing source: {source}")
    files = {Path(p.name): p.read_bytes() for p in TEMPLATE.glob("*.tex") if p.name != MAIN.name}
    files[MAIN] = source.read_bytes()
    if source.suffix.lower() == ".md":
        from ._markdown import render
        try:
            files[MAIN] = render(files[MAIN])
        except ValueError as error:
            raise ValueError(f"{source.name}: {error}") from error
    base = source.parent.resolve()
    for rel in map(Path, include):
        if rel.is_absolute() or ".." in rel.parts or not rel.parts:
            raise ValueError(f"Expected a path relative to the manuscript: {rel}")
        if rel in files or rel.parts[0].casefold() in {"fonts", "build"}:
            raise ValueError(f"Reserved or duplicate file: {rel}")
        src = (base / rel).resolve()
        if base not in src.parents or not src.is_file():
            raise ValueError(f"Invalid included file: {rel}")
        files[rel] = src.read_bytes()
    return files


def _compile(root, restored):
    # Retry each recovery at most once, even if both are needed.
    full = False
    while True:
        try:
            return compile_tex(MAIN, root=root, portable=True)
        except MissingGlyph as error:
            if full or "SerifSC-" not in str(error):
                raise
            full = True
            for weight in ("Regular", "Bold"):
                shutil.copyfile(full_font(weight), root / "fonts" / f"SerifSC-{weight}.otf")
        except RuntimeError:
            if not restored:
                raise
            for aux in restored:
                aux.unlink()
            restored.clear()


def build_pdf(source, output=None, *, include=(), cache=True):
    """Build a manuscript. Pass cache=False for an independent clean build."""
    source = _source(source)
    target = Path(output).absolute() if output else source.with_suffix(".pdf")
    if target.suffix.lower() != ".pdf" or target.is_symlink() or (target.exists() and not target.is_file()):
        raise ValueError("Output must be a regular .pdf path")
    files = _inputs(source, include)
    fonts = TEMPLATE / "fonts"
    record = BuildCache(source, target, files, fonts, __version__) if cache else None
    if record and record.hit:
        return target
    with TemporaryDirectory(prefix="academic-pdf-") as tmp:
        root = Path(tmp)
        shutil.copytree(fonts, root / "fonts")
        for name, data in files.items():
            dest = root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(data)
        pdf = _compile(root, record.restore(root) if record else [])
        data = pdf.read_bytes()
        publish(target, data, mode=0o666)
        if record:
            record.save(pdf.parent, data)
    return target
