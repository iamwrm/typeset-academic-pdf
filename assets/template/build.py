"""Compile from any directory with Python 3 and a standard XeLaTeX installation."""
import os, sys, argparse
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--previous", type=Path, help="Directory of the previous source project")
cli.add_argument("--side-by-side", action="store_true", help="Also create the two-column review")
args = cli.parse_args()
if args.side_by_side and not args.previous:
    cli.error("--side-by-side requires --previous")
previous = args.previous.resolve() if args.previous else None
os.chdir(root)
os.environ.setdefault("SOURCE_DATE_EPOCH", "1704067200")
out = Path("build")
out.mkdir(exist_ok=True)
for _ in range(2):
    subprocess.run(["xelatex", "-no-shell-escape", "-halt-on-error", "-file-line-error", "-interaction=batchmode",
                    "-output-directory=build", "main.tex"], check=True)
log = (out / "main.log").read_text(errors="replace")
for line in log.splitlines():
    if "Missing character" in line or "Overfull" in line:
        raise SystemExit(line)
print((out / "main.pdf").resolve())
if previous:
    review = [sys.executable, "review.py", str(previous)]
    subprocess.run(review, check=True)
    if args.side_by_side:
        subprocess.run(review + ["--side-by-side"], check=True)
