"""Compile the article and optional revision proofs with Tectonic."""
import argparse
import os
import re
import shutil
import subprocess
import sys
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from ._resources import icu_data
else:
    from _resources import icu_data


class MissingGlyph(RuntimeError):
    """A font in the document lacks a requested character."""


def engine():
    local = Path(sys.executable).with_name("tectonic.exe" if os.name == "nt" else "tectonic")
    found = local if local.is_file() else shutil.which("tectonic")
    if not found:
        raise RuntimeError("Tectonic not found. Put tectonic on PATH and retry.")
    return Path(found).absolute()


def compile_tex(tex, *, root=Path("."), portable=False):
    """Compile in isolation. Publish only a PDF that passed the log checks."""
    env = dict(os.environ)
    env.setdefault("SOURCE_DATE_EPOCH", "1704067200")
    if sys.platform == "linux" and os.uname().machine == "aarch64" and not env.get("ICU_DATA"):
        env["ICU_DATA"] = str(icu_data())
    root = root.resolve()
    out = root / "build"
    out.mkdir(exist_ok=True)
    # Proofs live under build/. Standard input keeps TeX rooted at the manuscript.
    proof = tex.parent != Path(".")
    # The portable workflow already runs in a private temporary directory.
    with (nullcontext(out) if portable else TemporaryDirectory(dir=out)) as stage:
        job = Path(stage) / ("texput" if proof else tex.stem)
        cmd = [engine(), "--untrusted", "--keep-logs", "-o", stage]
        if portable:
            cmd.append("--keep-intermediates")
        run = subprocess.run([*cmd, "-" if proof else tex], cwd=root, env=env, check=False,
                             input=(root / tex).read_bytes() if proof else None,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log = job.with_suffix(".log")
        if log.exists() and not portable:
            log = log.replace(out / tex.with_suffix(".log").name)
        report = run.stdout.decode(errors="replace") if run.returncode else log.read_text(errors="replace")
        error = re.search(r"^.*(?:Missing character|Overfull|undefined references|"
                          r"undefined citations|multiply defined labels).*$",
                          report, re.MULTILINE)
        if error and "Missing character" in error[0]:
            raise MissingGlyph(error[0])
        if run.returncode or error:
            raise RuntimeError(report.strip() if run.returncode else error[0])
        pdf = job.with_suffix(".pdf")
        return pdf if portable else pdf.replace(out / tex.with_suffix(".pdf").name)


def main(review_only=False):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("previous" if review_only else "--previous", type=Path, help="Previous source directory")
    cli.add_argument("--side-by-side", action="store_true", help="Create a two-column review")
    args = cli.parse_args()
    if args.side_by_side and not args.previous:
        cli.error("--side-by-side requires --previous")
    root = Path(__file__).resolve().parent
    try:
        if not review_only:
            print(compile_tex(Path("main.tex"), root=root), flush=True)
        if args.previous:
            from review import render
            modes = [False, True] if args.side_by_side and not review_only else [args.side_by_side]
            for side in modes:
                tex = Path("build") / ("paper-side.tex" if side else "paper-diff.tex")
                (root / tex.parent).mkdir(exist_ok=True)
                (root / tex).write_text(render(args.previous, root, side), encoding="utf-8")
                print(compile_tex(tex, root=root))
    except (RuntimeError, ValueError, OSError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
