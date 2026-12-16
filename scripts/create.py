"""Create an editable, self-contained Tectonic project in a new directory."""
from pathlib import Path
import argparse
import shutil

assets = Path(__file__).resolve().parents[1] / "assets"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("destination", type=Path)
parser.add_argument("--example", choices=["minimal", "euler-lagrange", "variational-memo"])
parser.add_argument("--system-cjk", action="store_true",
                    help="Use the installed full Noto Serif CJK SC for new Chinese text.")
args = parser.parse_args()
dest = args.destination.resolve()
if dest.exists():
    parser.error("Choose a new directory. Existing files are never overwritten.")
if assets.parent in dest.parents:
    parser.error("Choose a destination outside the skill.")
shutil.copytree(assets / "template", dest, ignore=shutil.ignore_patterns("__init__.py", "__pycache__"))
if args.example:
    shutil.copytree(assets / "examples" / args.example, dest, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("preview.pdf", "paper-diff.pdf", "paper-side.pdf"))
if args.system_cjk:
    (dest / "full-cjk.tex").write_text(
        "\\setmainfont{Noto Serif CJK SC}[Scale=.955]\n", encoding="utf-8")
print(dest / "main.tex")
