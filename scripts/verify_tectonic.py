"""Rebuild the examples with stock Tectonic and check their content and layout."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import fitz  # PyMuPDF

ROOT = Path(__file__).resolve().parents[1]


def compare(reference, generated, strict):
    with fitz.open(reference) as old, fitz.open(generated) as new:
        if len(old) != len(new) or old.get_toc() != new.get_toc():
            raise SystemExit(f"{reference}: page count or bookmarks changed")
        changed = 0
        for a, b in zip(old, new):
            where = f"{reference} page {a.number + 1}"
            if a.rect != b.rect or "".join(a.get_text().split()) != "".join(b.get_text().split()):
                raise SystemExit(f"{where}: page size or text changed")
            # Check vector art (including TikZ) while allowing fractional-point rounding.
            left, right = a.get_drawings(), b.get_drawings()
            if any(not (b.rect + (-1, -1, 1, 1)).contains(path["rect"]) for path in right
                   if not path["rect"].is_empty):
                raise SystemExit(f"{where}: drawing outside the page")
            if len(left) != len(right) or any(
                abs(u - v) > 1 for x, y in zip(left, right) for u, v in zip(x["rect"], y["rect"])
            ):
                raise SystemExit(f"{where}: vector count or bounds changed")
            x, y = [p.get_pixmap(dpi=120, colorspace=fitz.csGRAY).samples for p in (a, b)]
            if x != y:
                changed += sum(u != v for u, v in zip(x, y))
            if strict:
                if x != y or a.get_pixmap(dpi=300).samples != b.get_pixmap(dpi=300).samples:
                    raise SystemExit(f"{where}: different pixels in strict mode")
        print(f"{reference.parent.name}/{generated.stem}: {len(old)} pages, {changed} changed pixels at 120 dpi", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict-pixels", action="store_true",
                        help="Also require identical 120 dpi grayscale and 300 dpi RGB renders")
    parser.add_argument("--output", type=Path, default=ROOT / "output/pdf")
    args = parser.parse_args()
    with TemporaryDirectory() as work:
        outputs = []
        for name in ("minimal", "euler-lagrange", "variational-memo"):
            project = Path(work) / name
            subprocess.run([sys.executable, ROOT / "scripts/create.py", project,
                            "--example", name], check=True)
            command = [sys.executable, project / "build.py"]
            files = {"preview": "main"}
            if name == "euler-lagrange":
                command.extend(["--previous", project / "previous"])
                files["paper-diff"] = "paper-diff"
            subprocess.run(command, check=True)
            for ref, job in files.items():
                pdf = project / "build" / (job + ".pdf")
                filename = name + ("" if job == "main" else "-" + job) + ".pdf"
                compare(ROOT / "assets/examples" / name / (ref + ".pdf"), pdf, args.strict_pixels)
                outputs.append((pdf, filename))
        args.output.mkdir(parents=True, exist_ok=True)
        for pdf, filename in outputs:
            shutil.copyfile(pdf, args.output / filename)
        print("Content and layout checks passed.", args.output)


if __name__ == "__main__":
    main()
