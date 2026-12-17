---
name: academic-pdf
description: Create or revise academic PDF articles, lecture notes, technical handouts and prompt memos using Tectonic. Use for formal Chinese or bilingual typesetting, searchable mathematics, vector diagrams, code listings and categorized user-agent transcripts with reusable text attachments. Use for marked revisions with red deletions, green additions and optional side-by-side proofs.
---

# Academic PDF typesetting

Work from the user's material. Preserve the requested language, notation, claims and references. Choose the subject from the request. Treat the sample articles as independent demonstrations.

## Standalone manuscripts

For a repository that should contain only a manuscript and its PDF, use the [GitHub uvx command](README.md) with `academic-pdf paper.tex`. Use `--init` only for a new source. Include `\input{layout}` for articles and pass any extra files with `--include`. Use the full project workflow below for editable templates and revision proofs.

## Prompt memos

Keep existing LaTeX sources editable. When the user chooses Markdown, follow the [experimental template guide](README.md#实验性-markdown-模板). Start a new [transcript](template/memo.md) with `<!-- academic-pdf: template=prompt-memo -->` or a short prose article with `<!-- academic-pdf: template=article -->`. Read the title from the first heading. Run `academic-pdf memo.md` and deliver only the Markdown and PDF. Use a longer fence if the transcript contains a matching fence.

For a LaTeX transcript, follow the [prompt memo example](examples/prompt-memo/main.tex) and use the GitHub `main` branch. Load `\input{memo-layout}` once. Set `\title` and `\date`, then start the body with `\tableofcontents`. Use `\section` for topics, `\subsection` for categories and `\Cue` for individual bookmarks. Keep each `User` and `Agent` environment in the main file, with the opening and closing markers on separate lines. Preserve the original text, Markdown and indentation verbatim. Place editorial notes outside the conversation with `\MemoNote{...}`. Check the contents links and the embedded UTF-8 text files before sharing.

## Start a new document

Use Python 3.9+ and stock Tectonic on PATH. Run the following command from the skill directory, replacing the destination with a new writable path outside it. For new Chinese prose, use an installed full Noto Serif CJK SC family.

```sh
python3 scripts/create.py ../article --system-cjk
```

Edit the generated main.tex. Replace both titles, PDF metadata and all placeholder prose. Keep layout.tex and fonts/ together. For an existing manuscript, work in a separate copy and adapt its preamble and references without overwriting the source.

## Compose

- Use the monochrome A4 article defaults. Use section, subsection and subsubsection for stable numbered references, descending one level at a time. Let short documents omit unnecessary levels.
- Introduce symbols before using them. Put important equations in equation environments. Use label and eqref for references. Use label and ref for sections and figures.
- Set English phrases with \eng{...}, longer English passages in a grouped \lm scope, and math with unicode-math. Center each listing caption below the code. Use \example{name}{Caption} for examples/name.py or wrap a Verbatim environment in codeframe and place \codecaption{key}{Caption} immediately after \end{codeframe}. Keep numbers inside the 0.4 pt gray frame and captions outside. Split long examples at logical breaks to fit each frame on one page. Use a unique key per listing. Refer to code with 代码~\ref{code:key} 第 3 行. Line numbers restart at 1 and include blank lines.
- Draw precise diagrams in TikZ. Keep each reusable drawing in figures/name.tex, include it with \input{figures/name}, and place \figcap{key}{Caption} below the drawing. Refer to it with 图~\ref{fig:key}. Figures and listings share one sequence under the deepest numbered heading, in source order. For example, a figure followed by a listing under 1.2.1 gives 图 1.2.1.1 and 代码 1.2.1.2. Keep each caption with its object. Check labels and units against the text.
- Use the full example's explicit page breaks only when they serve the new document. Revise dense passages or split long listings before reducing type size.

## Revise an existing article

- Before editing, preserve the last accepted source, including sections and listings. Work on a separate copy. Place the updated build.py, review.py, _resources.py and revision.tex from [`template/`](template/) in the new project.
- For revisions run `python3 ../article/build.py --previous ../accepted`. Deliver build/main.pdf and build/paper-diff.pdf with the portable ZIP. Keep one integrated manuscript. Merge related explanatory notes into its relevant sections unless separate documents are requested. Use A+B on the entire article. Retain the title, every unchanged section, figures, listings, equation numbering, bookmarks and cross-references. Never substitute a changes-only extract for the full review. Use A for short prose edits and B for formulas, line-level code, longer passages and section additions or removals.
- Only when the user explicitly requests C or a side-by-side comparison, append `--side-by-side` and include build/paper-side.pdf as an extra. Do not carry the flag forward.
- For first editions build only the clean PDF. When prior source is unavailable, request it or manually compare verified changes in the PDFs. Read [Revision workflow](references/revisions.md) for limitations and fallback steps. Check unsupported structures manually. Never present a partial report as a complete comparison.

## Build and check

Run `python3 ../article/build.py`. Tectonic handles reruns for references and bookmarks. Inspect build/main.log for unresolved references, font substitutions or overflow. Render build/main.pdf and check headings, diagrams, code and page breaks. Verify the outline, extracted Chinese text and calculations. Run only trusted examples.

Deliver the finished PDF. If source is requested, include the generated project with dependencies and licenses and omit intermediate build files. See [Build and fonts](references/build.md) for alternate fonts, optional tests and troubleshooting.

## Reproduce the examples

With PyMuPDF installed, run `python3 scripts/verify_tectonic.py` to check all four examples and the full review against the Tectonic previews. For individual projects, run a pair from the skill directory, choosing fresh destinations. The examples use the bundled font subsets without a system Noto installation.

```sh
python3 scripts/create.py ../short-note --example minimal
python3 ../short-note/build.py

python3 scripts/create.py ../worked-paper --example euler-lagrange
python3 ../worked-paper/build.py

python3 scripts/create.py ../memo --example variational-memo
python3 ../memo/build.py

python3 scripts/create.py ../prompts --example prompt-memo
python3 ../prompts/build.py
```

- [Minimal source](examples/minimal/main.tex) and [one-page PDF](examples/minimal/preview.pdf) introduce the arithmetic mean through a quadratic loss and a Python check.
- [Full source](examples/euler-lagrange/main.tex) and [ten-page PDF](examples/euler-lagrange/preview.pdf) demonstrate bilingual headings, modular sections, TikZ and external code.
- [Variational memo](examples/variational-memo/main.tex) and [five-page PDF](examples/variational-memo/preview.pdf) demonstrate a research memo with numerical examples.
- [Prompt memo](examples/prompt-memo/main.tex) and [three-page PDF](examples/prompt-memo/preview.pdf) group twelve exchanges into six categories and attach each message as plain text.
- [Full review PDF](examples/euler-lagrange/paper-diff.pdf) compares the edited text with the previous brachistochrone lesson. Run `python3 ../worked-paper/build.py --previous ../worked-paper/previous` to reproduce it.
