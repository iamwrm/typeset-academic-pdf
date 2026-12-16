"""Typeset one manuscript without installing project files alongside it."""
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from . import template
from .template._resources import full_font
from .template.build import MissingGlyph, compile_tex

TEMPLATE = Path(template.__file__).parent


def _source(path):
    path = Path(path).absolute()
    if path.suffix.lower() != ".tex":
        raise ValueError("Expected a .tex source file")
    return path


def init_source(source):
    """Create an editable starter without replacing an existing manuscript."""
    path = _source(source)
    with path.open("xb") as new:
        new.write((TEMPLATE / "main.tex").read_bytes())
    return path


def build_pdf(source, output=None, *, include=()):
    """Build a LaTeX file, optionally staging additional source-relative files."""
    source = _source(source)
    if not source.is_file():
        raise FileNotFoundError(f"Missing source: {source}")
    target = Path(output).absolute() if output else source.with_suffix(".pdf")
    if target.suffix.lower() != ".pdf" or target.is_symlink():
        raise ValueError("Output must be a regular .pdf path")

    with TemporaryDirectory(prefix="academic-pdf-") as temp:
        root = Path(temp)
        shutil.copytree(TEMPLATE / "fonts", root / "fonts")
        for name in ("layout.tex", "revision.tex"):
            shutil.copyfile(TEMPLATE / name, root / name)
        shutil.copyfile(source, root / "main.tex")
        for item in include:
            relative = Path(item)
            if relative.is_absolute() or ".." in relative.parts or not relative.parts:
                raise ValueError(f"Expected a path relative to the manuscript: {item}")
            src = (source.parent / relative).resolve()
            dst = root / relative
            if source.parent.resolve() not in src.parents or not src.is_file():
                raise ValueError(f"Invalid included file: {item}")
            if dst.exists() or relative.parts[0] in {"fonts", "build"}:
                raise ValueError(f"Reserved or duplicate file: {item}")
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)

        try:
            pdf = compile_tex(Path("main.tex"), root=root, quiet=True)
        except MissingGlyph as error:
            if "SerifSC-" not in str(error):
                raise
            for weight in ("Regular", "Bold"):
                shutil.copyfile(full_font(weight), root / "fonts" / f"SerifSC-{weight}.otf")
            pdf = compile_tex(Path("main.tex"), root=root, quiet=True)

        # Keep the previous PDF intact if compilation or copying fails.
        target.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=target.parent) as stage:
            ready = Path(stage) / "document.pdf"
            shutil.copyfile(pdf, ready)
            ready.replace(target)
    return target
