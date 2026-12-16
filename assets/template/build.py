"""Compile the article and optional revision proofs with Tectonic."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def compile_tex(tex):
    """Run from the project root so all source and font paths resolve there."""
    engine = shutil.which("tectonic")
    if engine is None:
        raise SystemExit("Tectonic not found. Put tectonic on PATH and retry.")
    os.environ.setdefault("SOURCE_DATE_EPOCH", "1704067200")
    out = Path("build")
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
                input=tex.read_bytes() if proof else None, check=True)
        finally:
            log = Path(stage, job + ".log")
            if log.exists():
                log.replace(out / (tex.stem + ".log"))
        for line in (out / (tex.stem + ".log")).read_text(errors="replace").splitlines():
            if any(flag in line for flag in ("Missing character", "Overfull", "undefined references",
                                             "undefined citations", "multiply defined labels")):
                raise SystemExit(line)
        pdf = out / (tex.stem + ".pdf")
        Path(stage, job + ".pdf").replace(pdf)
    print(pdf.resolve(), flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--previous", type=Path, help="Directory of the previous source project")
    cli.add_argument("--side-by-side", action="store_true", help="Also create the two-column review")
    args = cli.parse_args()
    if args.side_by_side and not args.previous:
        cli.error("--side-by-side requires --previous")
    previous = args.previous.resolve() if args.previous else None
    os.chdir(Path(__file__).resolve().parent)
    compile_tex(Path("main.tex"))
    if previous:
        review = [sys.executable, "review.py", str(previous)]
        subprocess.run(review, check=True)
        if args.side_by_side:
            subprocess.run(review + ["--side-by-side"], check=True)


if __name__ == "__main__":
    main()
