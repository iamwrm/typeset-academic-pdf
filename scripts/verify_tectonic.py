"""Rebuild the examples with stock Tectonic and check their content and layout."""
import argparse
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import fitz  # PyMuPDF

if __package__:
    from .create import EXAMPLES, ROOT, create
else:
    from create import EXAMPLES, ROOT, create


def check_transcript(source, pdf):
    """Page renders cannot detect truncated attachments or lost whitespace."""
    turns = re.findall(rb"^\\begin\{(User|Agent)\}\r?\n(.*?)^\\end\{\1\}", source.read_bytes(), re.M | re.S)
    names = set(pdf.embfile_names())
    if not turns or len(turns) != len(names):
        raise SystemExit(f"{source}: expected one attachment per message")
    for i, (role, text) in enumerate(turns, 1):
        name = f"{i:03}-{role.decode()}.txt"
        if name not in names or pdf.embfile_get(name) != text:
            raise SystemExit(f"{source}: missing or changed {name}")


def links(page):
    return [(link.get("nameddest"), link.get("page"), link.get("uri")) for link in page.get_links()]


def compare(reference, generated, strict):
    with fitz.open(reference) as old, fitz.open(generated) as new:
        if len(old) != len(new) or old.get_toc() != new.get_toc():
            raise SystemExit(f"{reference}: page count or bookmarks changed")
        if reference.parent.name == "prompt-memo":
            for pdf in (old, new):
                check_transcript(reference.with_name("main.tex"), pdf)
        changed = 0
        for a, b in zip(old, new):
            where = f"{reference} page {a.number + 1}"
            if links(a) != links(b):
                raise SystemExit(f"{where}: link targets changed")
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
            if strict and (x != y or a.get_pixmap(dpi=300).samples != b.get_pixmap(dpi=300).samples):
                raise SystemExit(f"{where}: different pixels in strict mode")
            if x != y:
                changed += sum(u != v for u, v in zip(x, y))
        print(f"{reference.parent.name}/{generated.stem}: {len(old)} pages, {changed} changed pixels at 120 dpi", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict-pixels", action="store_true",
                        help="Also require identical 120 dpi grayscale and 300 dpi RGB renders")
    parser.add_argument("--output", type=Path, default=ROOT / "output/pdf")
    args = parser.parse_args()
    with TemporaryDirectory() as work, ThreadPoolExecutor(max_workers=4) as workers:
        jobs = []
        for name in EXAMPLES:
            project = create(Path(work) / name, name).parent
            for job_name in (("main", "paper-diff") if name == "euler-lagrange" else ("main",)):
                clean = job_name == "main"
                ref = ROOT / "examples" / name / ("preview.pdf" if clean else "paper-diff.pdf")
                cmd = [project / "build.py"] if clean else [project / "review.py", project / "previous"]
                job = workers.submit(subprocess.run, [sys.executable, *cmd], check=True)
                pdf = project / "build" / (job_name + ".pdf")
                jobs.append((job, ref, pdf, name + (".pdf" if clean else "-" + ref.name)))
        # Only subprocesses run concurrently. Keep all PyMuPDF calls on the main thread.
        for job, ref, pdf, _ in jobs:
            job.result()
            compare(ref, pdf, args.strict_pixels)
        args.output.mkdir(parents=True, exist_ok=True)
        for _, _, pdf, filename in jobs:
            shutil.copyfile(pdf, args.output / filename)
        print("Content and layout checks passed.", args.output)


if __name__ == "__main__":
    main()
