"""Run against an installed package from a fresh manuscript directory."""
import os
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from academic_pdf import build_pdf, init_source


class PortableTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "project"
        self.folder.mkdir()
        self.cache = Path(temp.name) / "cache"
        location = patch("academic_pdf._cache.cache_dir", return_value=self.cache)
        location.start()
        self.addCleanup(location.stop)
        self.source = self.folder / "研究 01.tex"

    def test_cli_starter_and_rebuild(self):
        subprocess.run(["academic-pdf", "--init", "--no-cache", self.source.name], cwd=self.folder, check=True)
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

    def test_standalone_prompt_memo(self):
        example = Path(__file__).resolve().parents[1] / "examples/prompt-memo/main.tex"
        self.source.write_bytes(example.read_bytes())
        pdf = build_pdf(self.source)
        self.assertTrue(pdf.read_bytes().startswith(b"%PDF-"))
        self.assertEqual(set(self.folder.iterdir()), {self.source, pdf})
        with self.assertRaisesRegex(ValueError, "Reserved"):
            build_pdf(self.source, include=["memo-layout.tex"])

    def test_markdown_starter_cache_and_separate_tex(self):
        md = self.source.with_suffix(".md")
        subprocess.run(["academic-pdf", "--init", "--no-cache", md.name], cwd=self.folder, check=True)
        pdf = md.with_suffix(".pdf")
        self.assertEqual(set(self.folder.iterdir()), {md, pdf})
        original, first = md.read_bytes(), pdf.read_bytes()
        with self.assertRaises(FileExistsError):
            init_source(md)
        self.assertEqual(md.read_bytes(), original)
        # A same-stem handwritten manuscript must never become a staging file.
        init_source(self.source)
        manuscript = self.source.read_bytes()
        self.assertEqual(build_pdf(md), pdf)
        with patch("academic_pdf.compile_tex", side_effect=AssertionError("unexpected build")):
            self.assertEqual(build_pdf(md).read_bytes(), first)
        md.write_bytes(original + b"\n**USER**\n\n~~~\nAnother question\n~~~\n")
        self.assertNotEqual(build_pdf(md).read_bytes(), first)
        self.assertEqual(self.source.read_bytes(), manuscript)
        self.assertEqual(set(self.folder.iterdir()), {md, pdf, self.source})

    def test_bad_memo_preserves_last_pdf(self):
        md = self.source.with_suffix(".md")
        pdf = md.with_suffix(".pdf")
        pdf.write_bytes(b"last good PDF")
        md.write_text("# Title\n## Topic\n**USER**\n~~~\nunfinished\n")
        with self.assertRaisesRegex(ValueError, "line 4: unclosed"):
            build_pdf(md)
        self.assertEqual(pdf.read_bytes(), b"last good PDF")
        self.assertEqual(set(self.folder.iterdir()), {md, pdf})

    def test_markdown_template_switch_and_unknown_template(self):
        md = init_source(self.folder / "README.md")
        original = md.read_bytes()
        self.assertTrue(original.startswith(b"<!-- academic-pdf: template=prompt-memo -->"))
        pdf = build_pdf(md)
        memo = pdf.read_bytes()
        article = b"<!-- academic-pdf: template=article -->\n\n# Title\n\n## Section\n\nOne paragraph.\n"
        md.write_bytes(article)
        paper = build_pdf(md).read_bytes()
        self.assertNotEqual(memo, paper)
        md.write_bytes(article.replace(b"article", b"unknown"))
        with self.assertRaisesRegex(ValueError, "README.md: line 1"):
            build_pdf(md)
        self.assertEqual(pdf.read_bytes(), paper)
        md.write_bytes(original)
        self.assertEqual(build_pdf(md).read_bytes(), memo)
        self.assertEqual(set(self.folder.iterdir()), {md, pdf})

    def test_reject_unsafe_paths(self):
        init_source(self.source)
        with self.assertRaises(ValueError):
            build_pdf(self.source, self.source)
        for invalid in ("../outside.tex", "layout.tex", self.source.absolute()):
            with self.subTest(path=invalid), self.assertRaises(ValueError):
                build_pdf(self.source, include=[invalid])

    def test_cache_checks_source_inputs_and_pdf(self):
        self.source.write_text(r"\documentclass{article}\begin{document}\input{part}\end{document}")
        part = self.folder / "part.tex"
        part.write_text("one")

        def build(**options):
            return build_pdf(self.source, include=["part.tex"], **options).read_bytes()

        first = build()
        with patch("academic_pdf.compile_tex", side_effect=AssertionError("unexpected build")):
            self.assertEqual(build(), first)
        timestamp = part.stat().st_mtime_ns
        part.write_text("two")
        os.utime(part, ns=(timestamp, timestamp))
        second = build()
        self.assertNotEqual(first, second)
        self.assertEqual(second, build(cache=False))
        self.source.with_suffix(".pdf").write_bytes(b"corrupted")
        self.assertEqual(build(), second)
        self.source.write_text(self.source.read_text().replace("part}", "part} three"))
        self.assertNotEqual(build(), second)
        part.unlink()
        with self.assertRaises(ValueError):
            build()

    def test_broken_or_disabled_cache_and_clean_retry(self):
        init_source(self.source)
        build_pdf(self.source, cache=False)
        self.assertFalse(self.cache.exists())
        pdf = build_pdf(self.source)
        record, = (self.cache / "builds").iterdir()
        record.write_bytes(b"invalid")
        build_pdf(self.source)
        self.assertNotEqual(record.read_bytes(), b"invalid")
        good = pdf.read_bytes()
        self.source.write_text(self.source.read_text().replace(r"\end{document}", r"\ref{gone}\end{document}"))
        with self.assertRaisesRegex(RuntimeError, "undefined references"):
            build_pdf(self.source)
        self.assertEqual(pdf.read_bytes(), good)
        self.assertEqual(set(self.folder.iterdir()), {self.source, pdf})

    def test_symlink_escape_and_duplicate_includes(self):
        init_source(self.source)
        (self.folder / "link").symlink_to(self.folder.parent / "outside")
        (self.folder.parent / "outside").write_bytes(b"outside")
        for include in (["link"], [self.source.name] * 2, ["fonts/extra.ttf"], ["build/main.log"]):
            with self.subTest(include=include), self.assertRaises(ValueError):
                build_pdf(self.source, include=include)
