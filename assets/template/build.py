"""Compile the article and optional revision proofs with Tectonic."""
import argparse
import os
import platform
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


class MissingGlyph(RuntimeError):
    """A font in the document lacks a requested character."""


def compile_tex(tex, *, root=Path("."), quiet=False):
    """Compile a project-relative source without changing the caller's directory."""
    local_engine = Path(sys.executable).with_name("tectonic.exe" if os.name == "nt" else "tectonic")
    engine = local_engine if local_engine.is_file() else shutil.which("tectonic")
    if engine is None:
        raise RuntimeError("Tectonic not found. Put tectonic on PATH and retry.")
    env = os.environ.copy()
    env.setdefault("SOURCE_DATE_EPOCH", "1704067200")
    if sys.platform == "linux" and platform.machine() == "aarch64" and not env.get("ICU_DATA"):
        if __package__:
            from ._resources import icu_data
        else:
            from _resources import icu_data
        env["ICU_DATA"] = str(icu_data())
    root = root.resolve()
    out = root / "build"
    out.mkdir(exist_ok=True)
    # Tectonic uses the input directory as its root. Read proofs from stdin
    # so build/paper-diff.tex can use the article's layout and fonts.
    proof = tex.parent != Path(".")
    with TemporaryDirectory(dir=out) as stage:
        job = "texput" if proof else tex.stem
        try:
            subprocess.run(
                [engine, "--untrusted", "--keep-logs", "-o", stage,
                 "-" if proof else str(tex)],
                input=(root / tex).read_bytes() if proof else None,
                cwd=root, env=env, check=True,
                stdout=subprocess.PIPE if quiet else None,
                stderr=subprocess.STDOUT if quiet else None)
        except subprocess.CalledProcessError as error:
            if quiet:
                raise RuntimeError(error.stdout.decode(errors="replace").strip()) from error
            raise
        finally:
            log = Path(stage, job + ".log")
            if log.exists():
                log.replace(out / (tex.stem + ".log"))
        for line in (out / (tex.stem + ".log")).read_text(errors="replace").splitlines():
            if "Missing character" in line:
                raise MissingGlyph(line)
            if any(flag in line for flag in ("Overfull", "undefined references",
                                             "undefined citations", "multiply defined labels")):
                raise RuntimeError(line)
        pdf = out / (tex.stem + ".pdf")
        Path(stage, job + ".pdf").replace(pdf)
    return pdf


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--previous", type=Path, help="Directory of the previous source project")
    cli.add_argument("--side-by-side", action="store_true", help="Also create the two-column review")
    args = cli.parse_args()
    if args.side_by_side and not args.previous:
        cli.error("--side-by-side requires --previous")
    previous = args.previous.resolve() if args.previous else None
    os.chdir(Path(__file__).resolve().parent)
    print(compile_tex(Path("main.tex")), flush=True)
    if previous:
        review = [sys.executable, "review.py", str(previous)]
        subprocess.run(review, check=True)
        if args.side_by_side:
            subprocess.run(review + ["--side-by-side"], check=True)


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        raise SystemExit(str(error))
