"""Exercise both review layouts and the materialized example history."""
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from academic_pdf.template.review import render

ROOT = Path(__file__).resolve().parents[1]


class ReviewTests(unittest.TestCase):
    def test_side_by_side_example(self):
        with TemporaryDirectory() as tmp:
            project = Path(tmp) / "article"
            subprocess.run([sys.executable, ROOT / "scripts/create.py", project,
                            "--example", "euler-lagrange"], check=True)
            old = project / "previous"
            subprocess.run([sys.executable, project / "review.py", old, "--side-by-side"], check=True)
            self.assertTrue((project / "build/paper-side.pdf").read_bytes().startswith(b"%PDF-"))
            path = "examples/check.py"
            before = (old / path).read_bytes()
            (project / path).write_text("print(42)")
            self.assertEqual((old / path).read_bytes(), before)
            for side in (False, True):
                proof = render(old, project, side)
                self.assertIn(r"\revline{del}", proof)
                self.assertIn(r"\revline{add}", proof)
                self.assertIn("print(42)", proof)

    def test_headings_equations_and_inline_edits(self):
        with TemporaryDirectory() as tmp:
            old, new = (Path(tmp).resolve() / s for s in ("old", "new"))
            for root, word in [(old, "one"), (new, "two")]:
                root.mkdir()
                (root / "main.tex").write_text(
                    r"\begin{document}" + "\n" + rf"\section{{{word}}}\label{{s}}" + "\n"
                    + f"A short {word} change.\n" + r"  \begin{equation}\label{e}" + f"\n{word}\n"
                    + r"  \end{equation}" + "\n" + rf"\figcap{{plot}}{{Figure {word}}}" + "\n"
                    + r"\end{document}")
            full = render(old, new)
            self.assertIn(r"\begin{equation}\label{e}\colorbox{add}", full)
            self.assertEqual(full.count(r"\label{e}"), 1)
            self.assertEqual(full.count(r"\label{s}"), 1)
            self.assertIn(r"\texorpdfstring", full)
            side = render(old, new, True)
            self.assertIn("Figure one", side)
            self.assertIn("Figure two", side)
            for proof in (full, side):
                self.assertIn(r"\removed{one}", proof)
                self.assertIn(r"\added{two}", proof)
            with self.assertRaisesRegex(ValueError, "No changes"):
                render(old, old, True)
