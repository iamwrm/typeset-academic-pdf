"""Run against an installed package from a fresh manuscript directory."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from typeset_academic_pdf import build_pdf, init_source


class PortableTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.source = self.folder / "研究 01.tex"

    def test_cli_starter_and_rebuild(self):
        subprocess.run(["academic-pdf", "--init", self.source.name], cwd=self.folder, check=True)
        pdf = self.source.with_suffix(".pdf")
        self.assertTrue(pdf.read_bytes().startswith(b"%PDF-"))
        manuscript = self.source.read_bytes()
        with self.assertRaises(FileExistsError):
            init_source(self.source)
        self.assertEqual(self.source.read_bytes(), manuscript)
        before = Path.cwd(), dict(os.environ)
        self.assertEqual(build_pdf(self.source).resolve(), pdf.resolve())
        self.assertEqual((Path.cwd(), dict(os.environ)), before)
        self.assertEqual(set(self.folder.iterdir()), {self.source, pdf})

    def test_failed_build_preserves_previous_pdf(self):
        self.source.write_text(r"\documentclass{article}\begin{document}\ref{missing}\end{document}")
        pdf = self.source.with_suffix(".pdf")
        pdf.write_bytes(b"last good PDF")
        with self.assertRaisesRegex(RuntimeError, "undefined references"):
            build_pdf(self.source)
        self.assertEqual(pdf.read_bytes(), b"last good PDF")
        self.assertEqual(set(self.folder.iterdir()), {self.source, pdf})

    def test_relative_input_and_output(self):
        self.source.write_text(
            r"\documentclass{article}\input{layout}\begin{document}\input{parts/one}\end{document}")
        part = self.folder / "parts" / "one.tex"
        part.parent.mkdir()
        part.write_text(r"\section{方法} $x^2$", encoding="utf-8")
        target = self.folder / "out" / "proof.pdf"
        self.assertEqual(build_pdf(self.source, target, include=["parts/one.tex"]), target)
        self.assertTrue(target.read_bytes().startswith(b"%PDF-"))

    def test_reject_unsafe_paths(self):
        init_source(self.source)
        with self.assertRaises(ValueError):
            build_pdf(self.source, self.source)
        for invalid in ("../outside.tex", "layout.tex", self.source.absolute()):
            with self.subTest(path=invalid), self.assertRaises(ValueError):
                build_pdf(self.source, include=[invalid])
