# Pandoc Heading TOC

A narrowly scoped Pandoc 3.15 writer wrapper for people who generate LaTeX fragments and include them in a larger LaTeX document. The stock writer can drop visible words from the optional section title when a heading contains an identified span or a footnote inside emphasis. The optional title is what a standard LaTeX section uses for the table of contents and running head.

    pandoc input.md -f markdown -t ./heading-toc.lua --wrap=none -o body.tex

For example, the heading `# One [two]{#here} three` gets the short title `One two three` instead of `One three`. The long title, anchor, label, and any footnote are left as Pandoc emitted them. The wrapper asks the same Pandoc executable to render the short title; it does not implement its own Markdown or TeX escaping.

An existing short title can also become invalid when an internal link or
a math root emits nested brackets. For example, the wrapper changes
`[Root \(\sqrt[3]{y}\)]` to `[{Root \(\sqrt[3]{y}\)}]` without changing the
long title, PDF bookmark, or label. It only wraps a balanced, ungrouped
nested argument, not brackets already protected by braces.

Use the built-in LaTeX writer when you need standalone output. This wrapper
edits only exact, unique matches for top-level headings without classes.
It skips raw blocks and raw inlines, and does not rebuild short titles
containing links or images; it may group the existing title only. It does
not repair internal link targets, claim to fix other Pandoc versions, or
validate PDF output.

## Check

With Pandoc 3.15 on PATH: `python test_titles.py`. You can also set the PANDOC environment variable to its executable path. Tests compare the real writer output with the wrapper output, including evidence for untreated headings, and do not require a TeX engine.
