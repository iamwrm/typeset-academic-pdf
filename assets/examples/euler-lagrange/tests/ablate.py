"""One factor per run. Start in the project root with python3 tests/ablate.py."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess, re, tempfile, os
import fitz

root = Path(__file__).resolve().parents[1]
os.chdir(root)
source = Path("tests/original.tex").read_text()
variants = {
    "control": None,
    "amsmath": r"amsmath,",
    "raggedbottom": r"\\raggedbottom\n",
    "display spacing": r"\\setlength\\(?:above|below)display.*\n",
    "heading spacing": r"\\renewcommand\\(?:sub)*section.*\n",
    "line breaking": r"\\XeTeXlinebreaklocale.*\n",
    "line spread": r"\\linespread.*\n",
    "fancyvrb": r",fancyvrb",
    "tikz": r"tikz,",
    "hyperref": r"\\usepackage\[unicode,.*\{hyperref\}\n",
}

def run(name):
    pattern = variants[name]
    tex = re.sub(pattern, "", source) if pattern else source
    assert not pattern or tex != source
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)
        (path/"test.tex").write_text(tex)
        # Two passes for the outline. Only the source change above differs.
        for _ in range(2):
            result = subprocess.run(
                ["xelatex", "-halt-on-error", "-interaction=nonstopmode", "test.tex"],
                cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if result.returncode:
                err = next((s for s in result.stdout.decode(errors="replace").splitlines()
                            if s.startswith("!")), "compile error")
                return [name, "FAIL", "-", "-", "-", err]
        log = (path/"test.log").read_text(errors="replace")
        with fitz.open(path/"test.pdf") as doc:
            pixels = [page.get_pixmap(dpi=120, colorspace=fitz.csGRAY).digest for page in doc]
            return [name, len(doc), len(doc.get_toc()), log.count("Overfull"),
                    log.count("Missing character"), pixels]

if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=int(os.getenv("JOBS", "2"))) as pool:
        rows = list(pool.map(run, variants))
    assert rows[0][1] == 4
    control = rows[0][-1]
    print("removed\tpages\tbookmarks\toverfull\tmissing\t120dpi vs control / error")
    for row in rows:
        if isinstance(row[-1], list):
            row[-1] = "identical" if row[-1] == control else "changed"
        print(*row, sep="\t")
