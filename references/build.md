# Build with Tectonic

For a standalone .tex file in another repository, follow the [uvx and Python guide](../README.md). The packaged command supplies its own Tectonic binary and compiles in a temporary directory.

## Full projects

Use Python 3.9+ and stock Tectonic on PATH. Check `tectonic --version` in the same shell as Python. The shipped previews were built with Tectonic 0.17.0. The first build downloads the required TeX resources into Tectonic’s cache.

All [examples](../examples/) share the scripts, layout and fonts in [`template/`](../template/). Run the generator from the repository root and build the resulting project.

```sh
python3 scripts/create.py ../memo --example variational-memo
python3 ../memo/build.py

python3 scripts/create.py ../prompts --example prompt-memo
python3 ../prompts/build.py
```

For a [prompt memo](../examples/prompt-memo/main.tex), load `\input{memo-layout}` in the preamble. It loads the shared layout and sets up the contents, bookmarks and plain-text attachments. Keep the `User` and `Agent` blocks in the main file. The template reads their original bytes from that file by line number. Keep each opening and closing marker on its own line.

Tectonic handles reruns for references and bookmarks. The scripts save logs in `build/` and reject reported missing characters, overfull boxes, unresolved references or citations, and duplicate labels. A failed run can leave an earlier successful PDF in place. Check the exit status and inspect the rendered pages.

## Check the examples

With PyMuPDF installed, run `python3 scripts/verify_tectonic.py`. It builds all four projects and the full revision proof in parallel, then checks the PDFs on the main thread. These builds always invoke Tectonic, including when the standalone command has cached a manuscript. It checks page counts and dimensions, bookmarks, link targets, whitespace-normalized text and vector drawing counts and bounds (1 pt tolerance). For the prompt memo it also compares each embedded text file with the corresponding message in the source, byte for byte. The script reports grayscale pixel differences at 120 dpi. Add `--strict-pixels` to require exact 120 dpi grayscale and 300 dpi RGB matches.

The `preview.pdf` in each example and `euler-lagrange/paper-diff.pdf` are the PDF references. Successful builds go to `output/pdf/`. Review intended changes before replacing the corresponding references.

## Check the mathematics

In a generated `euler-lagrange` project, install `tests/requirements.txt` in a virtual environment. Run `python3 tests/verify.py` after compiling. It runs the six trusted Python snippets in order, checks their results and verifies the article’s outline and captions. If `build/paper-diff.pdf` is present, it also checks the proof against the article.

## Font coverage

The compact Noto Serif CJK SC subsets cover the starter and all examples. Both weights use the same [pinned OTF files](../template/_resources.py) as the standalone builder. Their hashes are in [ORIGINAL-SHA256.txt](../template/fonts/ORIGINAL-SHA256.txt). To extend a subset, combine its Unicode character map with the characters in the new sources, then subset the original OTF with FontTools 4.69.1. Keep the original bounding boxes for Poppler and the U+2011 mapping for text extraction. Load the font with `recalcBBoxes=False` and `recalcTimestamp=False`.

For new Chinese text, use the full family with `--system-cjk`. To switch an existing project, create `full-cjk.tex` next to `main.tex` with this line.

```tex
\setmainfont{Noto Serif CJK SC}[Scale=.955]
```

For local OTF files, place both weights in `fonts/` and use this line instead.

```tex
\setmainfont{NotoSerifCJKsc-Regular.otf}[Path=fonts/,BoldFont=NotoSerifCJKsc-Bold.otf,Scale=.955]
```

Use [Noto Serif CJK](https://github.com/notofonts/noto-cjk/tree/main/Serif) or the Debian fonts-noto-cjk package. The included Latin Modern Roman, Latin Modern Math and Noto Sans Mono files load by path. Preserve the licenses when distributing fonts. To verify the bundled files from the skill directory, use `shasum -a 256 -c SHA256SUMS` on macOS or `sha256sum -c SHA256SUMS` on Linux.
