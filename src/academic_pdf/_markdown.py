"""Experimental Markdown inputs for the bundled Tectonic layouts."""
import re
from io import StringIO

_ESCAPES = str.maketrans({
    **{c: "\\" + c for c in "#$%&_{}"},
    "\\": r"\textbackslash{}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
})


def _inline(text, number):
    pieces = text.translate(_ESCAPES).split("`")
    if len(pieces) % 2 == 0:
        raise ValueError(f"line {number}: unclosed inline code")
    return "".join(r"\texttt{" + s + "}" if i % 2 else s for i, s in enumerate(pieces))


def _message(lines, role, opened):
    for number, line in lines:
        if line.strip():
            break
    else:
        raise ValueError(f"line {opened}: expected a fenced message after {role}")
    match = re.fullmatch(r"(~{3,}|`{3,})[ \t]*[\w.+-]*", line.rstrip())
    if not match:
        raise ValueError(f"line {number}: expected a code fence after {role}")
    fence = match[1]
    close = re.compile(r" {0,3}" + fence + fence[0] + r"*[ \t]*")
    body = []
    for _, row in lines:
        if close.fullmatch(row.rstrip("\r\n")):
            return "".join(body)
        body.append(row)
    raise ValueError(f"line {number}: unclosed {fence} fence")


def _environments(text):
    # A transcript may itself quote the closing delimiter of a LaTeX example.
    names, aliases = {}, []
    for role in ("User", "Agent"):
        name = role
        while "{" + name + "}" in text:
            name += "X"
        if name != role:
            aliases.append(rf"\newenvironment{{{name}}}{{\{role}}}{{\end{role}}}")
        names[role] = name
    return names, aliases


def _header(lines):
    """Read only the optional first-line directive. Never load a path from the document."""
    template = None
    for n, raw in lines:
        line = raw.rstrip()
        if not line:
            continue
        if line.startswith("<!--"):
            if template is not None:
                raise ValueError(f"line {n}: duplicate template directive")
            match = re.fullmatch(r"<!--\s*academic-pdf:\s*template=([\w-]+)\s*-->", line)
            if not match or match[1] not in {"prompt-memo", "article"}:
                raise ValueError(f"line {n}: expected template=prompt-memo or template=article")
            template = match[1]
        elif line.startswith("# ") and line[2:].strip():
            return template or "prompt-memo", line[2:].strip().translate(_ESCAPES)
        else:
            raise ValueError(f"line {n}: expected # Title")
    raise ValueError("missing # Title")


def _article(title, date):
    return [
        r"\input{layout}",
        r"\hypersetup{pdftitle={" + title + "}}",
        r"\begin{document}",
        r"{\centering{\LARGE\bfseries " + title + r"\par}",
        r"\smallskip{\ttfamily " + date + r"\par}" if date else "",
        "}",
    ]


def _memo(title, date, aliases, sections):
    return [
        r"\input{memo-layout}",
        r"\title{" + title + "}", r"\date{" + date + "}",
        r"\hypersetup{pdfauthor={academic-pdf},pdfsubject={排版对话}}",
        *aliases, r"\begin{document}", r"\tableofcontents" if sections else r"\MemoTitle",
    ]


def render(data):
    """Return a temporary main.tex without changing the Markdown source."""
    text = data.decode("utf-8-sig")
    lines = enumerate(StringIO(text), 1)
    template, title = _header(lines)
    memo = template == "prompt-memo"
    if memo:
        names, aliases = _environments(text)
    date = ""
    level = count = 0
    body = []
    for n, raw in lines:
        line = raw.rstrip()
        if not line:
            if not memo and body and body[-1]:
                body.append("")  # Paragraph break
        elif not body and not date and (m := re.fullmatch(
                r"(\d{4}[.-]\d\d[.-]\d\d)(?: +· +\[[^\]]+\]\(\S+\))*", line)):
            date = m[1]
        elif m := re.fullmatch(r"(#{2,4})[ \t]+(.+)", line):
            depth = len(m[1]) - 1
            if depth > level + 1:
                raise ValueError(f"line {n}: skipped heading level")
            level = depth
            command = "sub" * (depth - 1) + "section"
            body.append("\\" + command + "{" + m[2].translate(_ESCAPES) + "}")
        elif not memo:
            if re.match(r"\s*(?:<!--|#+\s|~{3,}|`{3,}|\*\*(?:USER|AGENT)\*\*)", line, re.I):
                raise ValueError(f"line {n}: article expects headings and plain paragraphs")
            body.append(_inline(line, n))
            count += 1
        elif m := re.fullmatch(r"\*\*(USER|AGENT)\*\*(?:\s*·\s*(.+))?", line, re.I):
            role = m[1].title()
            message = _message(lines, role, n)
            if m[2]:
                body.append(r"\Cue{" + m[2].translate(_ESCAPES) + "}")
            env = names[role]
            body.append(r"\begin{" + env + "}\n" + message + r"\end{" + env + "}")
            count += 1
        elif m := re.fullmatch(r"注(?:\s+|[：:] *)(.+)", line):
            body.append(r"\MemoNote{" + _inline(m[1], n) + "}")
        else:
            raise ValueError(f"line {n}: expected a heading, **USER**, **AGENT** or a note")
    if not count:
        if memo:
            raise ValueError("expected at least one fenced **USER** or **AGENT** message")
        raise ValueError("expected at least one article paragraph")

    preamble = _memo(title, date, aliases, level) if memo else _article(title, date)
    doc = [r"\documentclass[11pt,a4paper]{article}", *preamble, *body, r"\end{document}", ""]
    return "\n".join(doc).encode()
