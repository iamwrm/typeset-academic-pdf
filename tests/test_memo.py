"""Check template selection, document structure and verbatim message boundaries."""
import unittest

from academic_pdf._markdown import render


class MarkdownTests(unittest.TestCase):
    def test_explicit_memo_matches_legacy_and_keeps_quoted_directives(self):
        body = b"# Title\r\n**USER**\r\n~~~\r\n<!-- academic-pdf: template=article -->\r\n~~~\r\n"
        header = b"\xef\xbb\xbf<!-- academic-pdf: template=prompt-memo -->\r\n\r\n"
        self.assertEqual(render(header + body), render(body))
        self.assertIn(br"\input{memo-layout}", render(body))
        self.assertIn(b"<!-- academic-pdf: template=article -->\r\n", render(body))

    def test_article_uses_existing_layout(self):
        doc = render(b"<!-- academic-pdf: template=article -->\n# A & B\n2026-12-17\n"
                     b"## Results\nFirst line\ncontinued.\n\nSecond paragraph: 50%.\n").decode()
        self.assertIn(r"\input{layout}", doc)
        self.assertIn(r"\hypersetup{pdftitle={A \& B}}", doc)
        self.assertIn("2026-12-17", doc)
        self.assertIn("\\section{Results}\nFirst line\ncontinued.\n\nSecond paragraph: 50\\%.", doc)
        self.assertNotIn("memo-layout", doc)
        self.assertNotIn("academic-pdf:", doc)

    def test_bad_templates_and_mismatched_content(self):
        header = "<!-- academic-pdf: template=article -->\n"
        for name in ("unknown", "../layout", "", r"\input{malicious}"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "line 1"):
                render((header.replace("article", name) + "# Title\nText").encode())
        for content, error in [
            (header + header + "# Title\nText", "line 2"),
            (header + "# Title\n" + header + "Text", "line 3"),
            (header + "# Title\n**USER**\n~~~\nhi\n~~~", "line 3"),
            (header + "# Title\n## Topic", "article paragraph"),
        ]:
            with self.subTest(content=content), self.assertRaisesRegex(ValueError, error):
                render(content.encode())

    def test_memo_structure_and_metadata(self):
        doc = render("""# 标题

2026.12.16 · [PDF](preview.pdf) · [LaTeX](main.tex)

## 编译时间

### 比较重编耗时

**User** · 原稿没改

~~~text
怎么重编？
~~~

**AGENT**
```
academic-pdf paper.tex
```

注　在 macOS 上用 `v0.3.0`。
""".encode()).decode()
        self.assertIn(r"\input{memo-layout}", doc)
        self.assertIn(r"\title{标题}", doc)
        self.assertIn(r"\date{2026.12.16}", doc)
        self.assertNotIn("preview.pdf", doc)
        self.assertIn(r"""\section{编译时间}
\subsection{比较重编耗时}
\Cue{原稿没改}
\begin{User}
怎么重编？
\end{User}
\begin{Agent}
academic-pdf paper.tex
\end{Agent}
\MemoNote{在 macOS 上用 \texttt{v0.3.0}。}""", doc)

    def test_fences_preserve_raw_messages(self):
        raw = (b"## not a heading\r\n**AGENT**\r\n```python\r\n"
               b"\tx = '# $ % {}'   \r\n\r\n```\r\n~~~\r\n\\end{User}\r\n\\input{file}\r\n")
        doc = render(b"\xef\xbb\xbf# Title\r\n## Notes\r\n**USER**\r\n~~~~\r\n" + raw + b"~~~~~")
        self.assertIn(raw, doc)
        self.assertNotIn(br"\begin{User}", doc)
        self.assertIn(br"\date{}", doc)

    def test_escape_metadata_but_not_messages(self):
        text = r"100% #1 a_b $5 & {x} \input{file} ^ ~"
        md = f"# {text}\n## {text}\n**USER** · {text}\n~~~\n{text}\n~~~\n注 {text}"
        doc = render(md.encode()).decode()
        self.assertEqual(doc.count(text), 1)
        self.assertEqual(doc.count(r"100\% \#1 a\_b \$5 \& \{x\} \textbackslash{}input\{file\}"), 4)

    def test_short_memo_omits_empty_contents(self):
        doc = render(b"# Title\n**USER**\n~~~\nhello\n~~~")
        self.assertIn(br"\MemoTitle", doc)
        self.assertNotIn(br"\tableofcontents", doc)

    def test_reject_incomplete_or_unrecognized_input(self):
        for content, error in [
            ("ordinary prose", "line 1"),
            ("# Title\n### Skipped", "line 2"),
            ("# Title\n**USER**\nnot fenced", "line 3"),
            ("# Title\n**AGENT**", "line 2"),
            ("# T\n**USER**\n~~~~\n~~~", "line 3"),
            ("# T\n**USER**\n~~~\nhello\n~~~\nlost text", "line 6"),
            ("# T\n注 `typo", "line 2"),
            ("# Title\n## Topic", "at least one"),
        ]:
            with self.subTest(content=content), self.assertRaisesRegex(ValueError, error):
                render(content.encode())
