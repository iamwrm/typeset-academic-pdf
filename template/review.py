"""Render a full revision or a paired excerpt from two structured projects."""
import re
from difflib import SequenceMatcher
from itertools import zip_longest
from os.path import commonprefix
from typing import NamedTuple


class Unit(NamedTuple):
    kind: str
    raw: str
    value: str = ""
    key: str = ""
    number: str = ""
    caption: str = ""


DISPLAY = (r"(?ms)^[ \t]*(?:\\begin\{equation\*?\}.*?\\end\{equation\*?\}|\\\[.*?\\\]"
           r"|\\begin\{Verbatim\}.*?\\end\{Verbatim\})|^[^\n]+|^$")
LAYOUT = (r"\begin", r"\end", r"\noindent\begin", r"\input", r"\newpage", r"\clearpage",
          r"\par", r"\smallskip", r"\medskip", r"\vspace", r"\bigskip", r"\label", "%", "{")
LABEL = r"\\label\{[^}]+\}"


def read(root, name):
    path = (root / name).resolve()
    if root not in path.parents:
        raise ValueError("Project-relative paths only")
    return path.read_text(encoding="utf-8")


def document(root):
    pre, body = read(root, "main.tex").split(r"\begin{document}", 1)
    body = body.split(r"\end{document}", 1)[0]
    body = re.sub(r"\\input\{(sections/[^}]+?)(?:\.tex)?\}",
                  lambda m: read(root, m[1] + ".tex").rstrip(), body)
    return pre, list(units(body, root))


def units(body, root):
    """Keep raw TeX for unchanged material and isolate complete displays and listings."""
    numbers, titles, ordinal = [0, 0, 0], [], 0
    for raw in re.findall(DISPLAY, body):
        text = raw.strip()
        if heading := re.match(r"\\((?:sub){0,2}section)\{([^{}]*)\}(?:\\label\{([^}]+)\})?", text):
            level = heading[1].count("sub")
            numbers[level:] = [numbers[level] + 1] + [0] * (2 - level)
            titles = titles[:level] + [heading[2]]
            ordinal = 0
            yield Unit("heading", raw, heading[2], heading[3] or "/".join(titles),
                       ".".join(map(str, numbers[:level + 1])))
        elif example := re.fullmatch(r"\\example\{([^{}]+)\}\{(.*)\}", text):
            ordinal += 1
            code = read(root, f"examples/{example[1]}.py").rstrip("\n")
            number = ".".join(map(str, [v for v in numbers if v] + [ordinal]))
            yield Unit("listing", raw, code, example[1], number, example[2])
        elif text.startswith(r"\begin{Verbatim}"):
            yield Unit("verbatim", raw, text.split("}", 1)[1].removesuffix(r"\end{Verbatim}").strip("\n"))
        elif text.startswith((r"\begin{equation", r"\[")):
            value = re.sub(r"\\(?:begin|end)\{equation\*?\}|\\\[|\\\]|" + LABEL, "", text)
            yield Unit("math", raw, value.strip())
        elif caption := re.fullmatch(r"\\(?:figcap|codecaption)\{[^{}]*\}\{(.*)\}", text):
            ordinal += 1
            yield Unit("caption", raw, caption[1])
        elif not text or text.startswith(LAYOUT):
            yield Unit("layout", raw)
        else:
            yield Unit("text", raw, raw)


def diff(a, b):
    return SequenceMatcher(None, a, b, autojunk=False).get_opcodes()


def macro(name, *args):
    return "\\" + name + "".join("{" + value + "}" for value in args)


def inline(a, b, side):
    """Only mark short prose edits. Never split math or TeX commands."""
    if a.count("$") % 2 or b.count("$") % 2 or re.search(r"[\\{}&_~^%#]", re.sub(r"\$[^$]*\$", "", a + b)):
        return None
    x, y = (re.findall(r"\$[^$]*\$|[a-zA-Z0-9]+|.", s) for s in (a, b))
    start = len(commonprefix([x, y]))
    end = len(commonprefix([x[start:][::-1], y[start:][::-1]]))
    i, j = len(x) - end, len(y) - end
    # Merge nearby edits so short Chinese phrases stay readable.
    ops = diff(x, y) if max(i, j) - start > 14 else [
        ("equal", 0, start, 0, start), ("replace", start, i, start, j), ("equal", i, len(x), j, len(y))]
    edits = [max(j-i, l-k) for op, i, j, k, l in ops if op != "equal"]
    if len(edits) > 2 or sum(edits) > max(3, .64 * max(len(x), len(y))):
        return None
    left, right, mixed = [], [], []
    for op, i, j, k, l in ops:
        u, v = "".join(x[i:j]), "".join(y[k:l])
        if op != "equal":
            if max(len(u), len(v)) > 20 or "$" in u + v:
                return None
            u, v = u and macro("removed", u), v and macro("added", v)
            mixed.append(u)
        left.append(u)
        right.append(v)
        mixed.append(v)
    if side:
        return macro("pair", "".join(left), "".join(right))
    return r"{\raggedright " + r"\allowbreak{}".join(filter(None, mixed)) + r"\par}"


ESCAPE = str.maketrans({**{c: "\\" + c for c in " {}%#_$&"}, "\\": r"\textbackslash{}",
                        "^": r"\textasciicircum{}", "~": r"\textasciitilde{}"})


def listing(a, b, side):
    def rows(lines, start, end, style):
        return [rf"\revline{style}{{{i+1}}}{{{lines[i].expandtabs(4).translate(ESCAPE)}}}"
                for i in range(start, end)]

    def box(items):
        return r"\begin{codeframe}\small" + "\n".join(items) + r"\end{codeframe}" if items else ""

    x, y = (u.value.splitlines() if u else [] for u in (a, b))
    left, right, merged = [], [], []
    for op, i, j, k, l in diff(x, y):
        same = op == "equal"
        old = rows(x, i, j, "{white}{}" if same else "{del}{$-$}")
        new = rows(y, k, l, "{white}{}" if same else "{add}{$+$}")
        left.extend(old)
        right.extend(new)
        merged.extend(new if same else old + new)
    if side:
        def column(item, lines):
            caption = rf"\par\centering\small 代码 {item.number}\quad {item.caption}" if item and item.caption else ""
            return box(lines) + caption
        return macro("pair", column(a, left), column(b, right))
    if (a or b).kind == "verbatim":
        return r"\begingroup\small " + "\n".join(merged) + r"\endgroup"
    if b:
        cap = b.caption
        if a and a.caption != cap:
            cap = macro("removed", a.caption) + macro("added", cap)
        caption = macro("codecaption", b.key, cap)
    else:
        caption = rf"\deletedblock{{代码 {a.number}\quad {a.caption}}}"
    return (r"\par\smallskip\noindent\begin{minipage}{\linewidth}" + box(merged) + caption
            + r"\end{minipage}\par\smallskip")


def mark(item, old, side):
    if not item or item.kind == "layout" or (item.kind == "caption" and not side):
        return item.raw if item and not old else ""
    value = item.value
    if item.kind == "heading":
        if not old and not side:
            title = macro("texorpdfstring", macro("added", value), value)
            return item.raw.replace("{" + value + "}", "{" + title + "}", 1)
        value = rf"\textbf{{{item.number}\quad {value}}}"
    if item.kind == "math":
        if not side and not old and item.raw.lstrip().startswith(r"\begin{equation}"):
            labels = "".join(re.findall(LABEL, item.raw))
            return r"\begin{equation}" + labels + r"\colorbox{add}{$\displaystyle " + value + r"$}\end{equation}"
        value = r"\centering$\displaystyle " + value + "$"
    return macro("deletedblock", re.sub(LABEL, "", value)) if old else macro("addedblock", value)


def edit(a, b, side):
    if a and b and a.kind != b.kind:
        return edit(a, None, side) + "\n" + edit(None, b, side)
    if (a or b).kind in ("listing", "verbatim"):
        return listing(a, b, side)
    if a and b and a.kind == "text":
        short = inline(a.value, b.value, side)
        if short:
            return short
    left, right = mark(a, True, side), mark(b, False, side)
    return macro("pair", left, right) if side else "\n".join(filter(None, (left, right)))


def aligned(old, new, key):
    """Use the same edit alignment for whole sections and individual source units."""
    for op, i, j, k, end in diff(list(map(key, old)), list(map(key, new))):
        yield op, old[i:j], new[k:end]


def split_prose(old, new):
    """Recognize a paragraph split by an insertion, keeping both original ends plain."""
    if len(old) != 1 or old[0].kind != "text" or any(u.raw and u.kind != "text" for u in new):
        return
    text = [i for i, unit in enumerate(new) if unit.raw]
    if len(text) < 2:
        return
    first, last = new[text[0]].raw, new[text[-1]].raw
    prefix = old[0].raw.removesuffix(last)
    if old[0].raw.endswith(last) and first.startswith(prefix):
        yield prefix
        if first != prefix:
            yield macro("addedblock", first[len(prefix):])
        yield from (mark(unit, False, False) for unit in new[text[0]+1:text[-1]])
        yield last


def changes(old, new, side=False):
    for op, before, after in aligned(old, new, lambda u: (u.raw, u.value)):
        if op == "equal":
            if not side:
                yield from (u.raw for u in after)
        elif not side and (split := list(split_prose(before, after))):
            yield from split
        else:
            yield from (edit(a, b, side) for a, b in zip_longest(before, after))


def sections(items):
    groups = {}
    for unit in items:
        if unit.kind == "heading":
            if unit.key in groups:
                raise ValueError("Use unique heading labels or titles")
            body = []
            groups[unit.key] = (unit, body)
        elif groups and unit.kind != "layout":
            body.append(unit)
    if not groups:
        raise ValueError("Use numbered headings on their own lines")
    return list(groups.values())


def columns(old, new):
    for _, before, after in aligned(sections(old), sections(new), lambda group: group[0].key):
        for (left, a), (right, b) in zip_longest(before, after, fillvalue=(None, [])):
            rows = list(changes(a, b, side=True))
            if left != right:
                yield edit(left, right, True)
            elif rows:
                yield macro("revheading", rf"{right.number}\quad {right.value}")
            yield from rows


SIDE = r"""\documentclass[11pt,a4paper,landscape]{article}
\input{layout}\input{revision}\begin{document}\setlength{\parindent}{0pt}
{\LARGE\bfseries 修订对照}\hfill{\small\color{oldink}$-$ 删除}\qquad{\small\color{newink}$+$ 新增}\par\medskip\hrule\medskip
\pair{\textbf{原稿}}{\textbf{修订稿}}"""


def render(old, new, side=False):
    old, new = old.resolve(), new.resolve()
    _, before = document(old)
    pre, after = document(new)
    if side:
        rows = list(columns(before, after))
        if not rows:
            raise ValueError("No changes in supported sections.")
        return "\n\\par\\smallskip\n".join([SIDE, *rows, r"\end{document}"]) + "\n"
    source = "\n".join([pre, r"\input{revision}", r"\begin{document}",
                        *changes(before, after), r"\end{document}", ""])
    if (new / "review-breaks.txt").exists():
        for anchor in read(new, "review-breaks.txt").splitlines():
            if anchor == "!flow":
                source = source.replace("\n\\newpage\n", "\n")
            elif anchor and source.count(anchor) == 1:
                source = source.replace(anchor, "\\newpage\n" + anchor)
    return source


if __name__ == "__main__":
    from build import main
    main(review_only=True)
