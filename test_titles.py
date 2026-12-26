import os
from pathlib import Path
import subprocess
import unittest

HERE = Path(__file__).resolve().parent
PANDOC = os.environ.get("PANDOC", "pandoc")

def render(source, writer):
    return subprocess.run(
        [PANDOC, "-f", "markdown", "-t", writer, "--wrap=none"],
        input=source, encoding="utf-8", capture_output=True,
        cwd=HERE, check=True,
    ).stdout

class TestHeadingTitles(unittest.TestCase):
    def patch(self, source, before, after):
        baseline = render(source, "latex")
        self.assertIn(before, baseline)
        self.assertEqual(render(source, "./heading-toc.lua"), baseline.replace(before, after, 1))

    def test_span(self):
        self.patch("# One [two]{#here} three\n",
                   r"\section[One three]", r"\section[One two three]")

    def test_emphasis(self):
        source = "# One *very bold[^1] claim* here\n\n[^1]: Note.\n"
        self.patch(source, r"\section[One here]", r"\section[One \emph{very bold claim} here]")
        self.assertIn(r"\footnote{Note.}", render(source, "./heading-toc.lua"))

    def test_missing_optional_title(self):
        self.patch("# [Only words]{#inner}\n",
                   r"\section{", r"\section[Only words]{")

    def test_short_title_protects_internal_link_argument(self):
        src = "# First {#anchor}\n\n# Go [back](#anchor)[^n]\n\n[^n]: Note.\n"
        self.patch(src, r"\section[Go \hyperref[anchor]{back}]",
                   r"\section[{Go \hyperref[anchor]{back}}]")

    def test_short_title_protects_math_root_argument(self):
        src = "# Root $\\sqrt[3]{y}$[^n]\n\n[^n]: Note.\n"
        self.patch(src, r"\section[Root \(\sqrt[3]{y}\)]",
                   r"\section[{Root \(\sqrt[3]{y}\)}]")

    def test_brackets_already_grouped_by_pandoc_are_unchanged(self):
        src = "# Code `list[2]`[^n]\n\n[^n]: Note.\n"
        baseline = render(src, "latex")
        self.assertIn(r"\texttt{list{[}2{]}}", baseline)
        self.assertEqual(render(src, "./heading-toc.lua"), baseline)

    def test_raw_block_untouched(self):
        source = "# One [two]{#here} three\n\n```{=latex}\n\\clearpage\n```\n"
        self.assertEqual(render(source, "latex"), render(source, "./heading-toc.lua"))

    def test_plain_header_and_body(self):
        source = "# Plain heading\n\nA normal [link](https://example.test/).\n"
        self.assertEqual(render(source, "latex"), render(source, "./heading-toc.lua"))

    def test_skips_unsupported(self):
        for src in ("# One [two]{#here} three {.unnumbered}\n",
                    "# One [two]{#here} [link](https://example.test/)\n",
                    r"# One [two]{#here} \[Square\]" + "\n",
                    "# One [two]{#here} ![pic](img.png)\n"):
            with self.subTest(src=src):
                self.assertEqual(render(src, "latex"), render(src, "./heading-toc.lua"))

if __name__ == "__main__":
    unittest.main()
