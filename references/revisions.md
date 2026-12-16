# Revision workflow

Compare source projects. Keep the old and new source trees separate, including external code files. Run only trusted TeX, even with shell escape disabled.

## Commands

Run from the generated project. Resolve the previous directory relative to the working directory.

- First edition — `python3 build.py`
- Revised edition — `python3 build.py --previous ../old-project`
- Explicit request for C — `python3 build.py --previous ../old-project --side-by-side`
- Review only — `python3 review.py ../old-project`
- C alone, on request — `python3 review.py ../old-project --side-by-side`

A+B reproduces the whole current article in source order. Apply marks in place and leave unchanged material intact. Deleted headings and equations must not consume live numbers. Keep stable reference keys. Check the full outline in both PDFs. Allow page breaks to move if inserted material needs space. Red strikethrough and green highlights mark short prose substitutions. Longer replacements and equations use red minus and green plus rows. The framed code retains context. Deleted lines use old numbers. Added and unchanged lines use current numbers. A replaced line may have the same number twice. C pairs old and new blocks across a landscape sheet. A blank side indicates a one-sided change. Send only outputs from the current build.

## Source conventions

- Start each numbered heading on its own line. Use simple titles in section, subsection and subsubsection. Use simple stable labels on the same line to preserve cross-references. The full review displays renamed headings as deletions and additions.
- Use one prose unit per source line. Keep short math within dollar signs. Put displays in equation, equation* or backslash-bracket displays. Write code with the template's example macro or Verbatim.
- Keep material in main.tex or directly included sections/*.tex. The full proof uses the current preamble, title and layout. Verify changed front matter, drawings, nested inputs, structural TeX commands and custom macros separately. External image and drawing edits are not automatically highlighted. C remains an optional paired excerpt of changed blocks.
- Each shaded block, listing or paired row must fit on a page. Inspect minipages, references, floats and custom commands. If necessary, copy build/paper-diff.tex or build/paper-side.tex to a separate review source in the project. Replace affected rows with self-contained TeX using revision.tex, resolve references to literal numbers and compile that proof from the project root with `tectonic --untrusted --keep-logs -o build proof.tex`. Preserve the clean manuscript.
- Verify the revised PDF, both sides of each replacement and line numbers against the sources. Compare the changed file list with the report. If no supported changes are detected, investigate excluded material before delivering.

## Demonstration

Generate the euler-lagrange example, then run `python3 build.py --previous previous` in that project. The generated `previous/` folder contains the complete earlier source snapshot. The repository stores only the differing files in `examples/euler-lagrange/previous/`. The generator copies shared sections, figures and listings into independent files before applying that snapshot. Edit the generated project when comparing revisions. Compare main.pdf and paper-diff.pdf in build/. The latter preserves both derivations, including unchanged figures and the numerical comparison in the final section.

For proof-only pagination, put one unique TeX fragment per line in review-breaks.txt next to main.tex. The full review inserts a page break immediately before each unique match. Remove stale hints after a new revision.
Start this file with !flow to let the full proof paginate continuously across standalone newpage commands. Subsequent anchors still insert proof-only breaks.
