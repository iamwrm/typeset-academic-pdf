# Build and fonts

Use a standard TeX Live installation with XeLaTeX, article, geometry, unicode-math, fontspec, hyperref, fancyvrb, TikZ and Latin Modern. Python's standard library suffices for project creation and compilation. The compiler runs twice to resolve the outline and cross-references. On failure inspect build/main.log. In an editor select main.tex as the root and XeLaTeX as the engine.

## Font coverage

The compact Noto Serif CJK SC subsets cover the starter and both samples. For a new Chinese text, use the full family with --system-cjk. To switch an existing generated project, create full-cjk.tex next to main.tex containing:

```tex
\setmainfont{Noto Serif CJK SC}[Scale=.955]
```

Alternatively place full licensed OTFs in fonts/ and use:

```tex
\setmainfont{NotoSerifCJKsc-Regular.otf}[Path=fonts/,BoldFont=NotoSerifCJKsc-Bold.otf,Scale=.955]
```

Use [Noto Serif CJK](https://github.com/notofonts/noto-cjk/tree/main/Serif) or the Debian fonts-noto-cjk package. ORIGINAL-SHA256.txt identifies the source TTC files used for subsetting, face 2. The included Latin Modern Roman, Latin Modern Math and Noto Sans Mono files load by path. Preserve the licenses when distributing fonts. To verify bundled files, run `sha256sum -c SHA256SUMS` from the skill directory before editing.

## Worked example only

In the generated euler-lagrange project, install the optional tests/requirements.txt in a virtual environment and run `python3 tests/verify.py` after compiling. This compares the ten pages and numbered outline against the numbered reference, checks grayscale rendering at 120 dpi and runs the six trusted Python snippets in order. Run check after perturb, and compare after solve. Different TeX or rendering versions can change pixels.

The historical single-removal experiments are in tests/results.tsv. To repeat them with the original system font families installed, run `python3 tests/ablate.py`. The test fixture tests/original.tex is specific to that paper. For a new paper, check the actual requested structure and content.
