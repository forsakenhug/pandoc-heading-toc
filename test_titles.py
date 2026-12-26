import os
from pathlib import Path
import subprocess
import tempfile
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

    def test_referenced_heading_span_gets_matching_label(self):
        src = "# One [two]{#here} three\n\nSee [two](#here).\n"
        baseline = render(src, "latex")
        fixed = render(src, "./heading-toc.lua")
        self.assertIn(r"\hyperref[here]{two}", baseline)
        self.assertNotIn(r"\label{here}", baseline)
        self.assertIn(r"\protect\hypertarget{here}{}\label{here}{two}", fixed)
        self.assertIn(r"\hyperref[here]{two}", fixed)
        self.assertEqual(fixed, baseline.replace(r"\section[One three]", r"\section[One two three]").replace(
            r"\protect\hypertarget{here}{}", r"\protect\hypertarget{here}{}\label{here}", 1))

    def test_no_new_heading_label_when_already_defined(self):
        src = "# One [two]{#same} three\n\n[Body]{#same}. See [two](#same).\n"
        self.assertEqual(render(src, "./heading-toc.lua").count(r"\label{same}"), 1)

    def test_no_new_heading_label_when_target_is_ambiguous(self):
        src = "# One [two]{#same}\n\n# Three [four]{#same}\n\nSee [two](#same).\n"
        self.assertNotIn(r"\label{same}", render(src, "./heading-toc.lua"))

    @unittest.skipUnless(os.environ.get("TECTONIC"), "set TECTONIC with a cached bundle for PDF QA")
    def test_pdf_link_resolves_to_section_on_previous_page(self):
        source = "# Start\n\nBREAKPAGE\n\n# One [two]{#here} three\n\nBREAKPAGE\n\nSee [two](#here).\n"
        with tempfile.TemporaryDirectory() as tmp:
            for name, writer in (("baseline", "latex"), ("fixed", "./heading-toc.lua")):
                fragment = render(source, writer).replace("BREAKPAGE", r"\newpage")
                tex = Path(tmp) / (name + ".tex")
                tex.write_text("\\documentclass{article}\n\\usepackage{hyperref}\n"
                               "\\begin{document}\n" + fragment + "\n\\end{document}\n",
                               encoding="utf-8")
                subprocess.run([os.environ["TECTONIC"], "-C", "-k", "--keep-logs", "--untrusted",
                                str(tex)], cwd=tmp, check=True, capture_output=True)
            baseline = (Path(tmp) / "baseline.log").read_text(encoding="utf-8")
            fixed = (Path(tmp) / "fixed.log").read_text(encoding="utf-8")
            aux = (Path(tmp) / "fixed.aux").read_text(encoding="utf-8")
            self.assertIn("Hyper reference `here' on page 3 undefined", baseline)
            self.assertNotIn("undefined references", fixed)
            self.assertIn(r"\newlabel{here}{{2}{2}{One two three}{section.2}", aux)
            self.assertTrue((Path(tmp) / "fixed.pdf").read_bytes().startswith(b"%PDF-"))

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
