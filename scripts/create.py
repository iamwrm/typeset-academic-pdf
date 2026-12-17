"""Create an editable, self-contained Tectonic project in a new directory."""
import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ("minimal", "euler-lagrange", "variational-memo", "prompt-memo")


def create(dest, example=None, system_cjk=False):
    dest = dest.resolve()
    if dest.exists() or ROOT in dest.parents:
        raise ValueError("Choose a new directory outside the repository.")
    skip_template = shutil.ignore_patterns("__init__.py", "__pycache__", "build", "memo.md")
    shutil.copytree(ROOT / "template", dest, ignore=skip_template)
    if example:
        src = ROOT / "examples" / example
        skip = shutil.ignore_patterns("preview.pdf", "paper-diff.pdf", "paper-side.pdf", "__pycache__", "previous")
        shutil.copytree(src, dest, dirs_exist_ok=True, ignore=skip)
        if (src / "previous").is_dir():
            # Materialize independent copies before overlaying the old revision.
            for folder in ("examples", "figures", "sections"):
                shutil.copytree(src / folder, dest / "previous" / folder, ignore=skip)
            shutil.copytree(src / "previous", dest / "previous", dirs_exist_ok=True, ignore=skip)
    if system_cjk:
        (dest / "full-cjk.tex").write_text("\\setmainfont{Noto Serif CJK SC}[Scale=.955]\n", encoding="utf-8")
    return dest / "main.tex"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--example", choices=EXAMPLES)
    parser.add_argument("--system-cjk", action="store_true", help="Use the installed full Noto Serif CJK SC")
    args = parser.parse_args()
    try:
        print(create(args.destination, args.example, args.system_cjk))
    except ValueError as error:
        parser.error(str(error))
