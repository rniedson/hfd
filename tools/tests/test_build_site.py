import html
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import build_site  # noqa: E402


class Markdown(unittest.TestCase):
    """The Markdown subset the site's sources use."""

    def setUp(self):
        self.b = build_site.Builder(ROOT, Path(tempfile.mkdtemp()))
        self.b.plan()
        self.page = build_site.Page(self.b, "manual/index.html", "docs/manual/README.md", "t")

    def tearDown(self):
        shutil.rmtree(self.b.out)

    def test_slug_is_githubs(self):
        self.assertEqual(build_site.slug("Part 01 — Camera and movement"), "part-01--camera-and-movement")
        self.assertEqual(build_site.slug("`hfd.py` reference"), "hfdpy-reference")
        self.assertEqual(build_site.slug("What changed in 6.0"), "what-changed-in-60")

    def test_inline(self):
        html = self.page.inline("A **bold** `x < y` and [the text](LICENSE-DOCS.md) <br><b>kept</b> & 1 < 2")
        self.assertIn("<strong>bold</strong>", html)
        self.assertIn("<code>x &lt; y</code>", html)
        self.assertIn('href="https://github.com/rniedson/hfd/blob/main/docs/manual/LICENSE-DOCS.md"', html)
        self.assertIn("<br><b>kept</b>", html)
        self.assertIn("&amp; 1 &lt; 2", html)

    def test_an_anchor_of_the_manual_goes_to_its_part_page(self):
        html = self.page.inline("[Camera](#part-01--camera-and-movement)")
        self.assertIn('href="01-camera-and-movement/"', html)

    def test_a_link_to_a_page_of_the_site_stays_on_the_site(self):
        page = build_site.Page(self.b, "showcases/price-check-tokens/index.html", "docs/showcases/price-check-tokens.md", "t")
        self.assertIn('href="../../demo/"', page.inline("[demo](../demo/README.md)"))
        self.assertIn('href="../"', page.inline("[all](README.md)"))

    def test_an_image_is_copied_next_to_the_site(self):
        html = self.page.inline('<img src="visual/assets/CAM001.png" width="190" alt="Dolly In">')
        self.assertIn('src="../media/docs/manual/visual/assets/CAM001.png"', html)
        self.assertNotIn("width=", html)
        self.assertTrue((self.b.out / "media/docs/manual/visual/assets/CAM001.png").is_file())

    def test_an_image_table_becomes_a_gallery(self):
        html = self.page.render(["|   |   |", "|:---:|:---:|", "| a<br><b>A</b> | b |"])
        self.assertIn('<div class="gallery">', html)
        self.assertEqual(html.count('<figure class="tile">'), 2)

    def test_a_table_with_a_header_stays_a_table(self):
        html = self.page.render(["| Step | Credits |", "|---|:---:|", "| plan | 0 |"])
        self.assertIn("<th>Step</th>", html)
        self.assertIn('<td class="center">0</td>', html)

    def test_fenced_code_and_mermaid(self):
        html = self.page.render(["```bash", "echo '<hi>'", "```", "", "```mermaid", "flowchart LR", "", "  A --> B", "```"])
        self.assertIn('<pre><code class="language-bash">echo \'&lt;hi&gt;\'</code></pre>', html)
        self.assertIn('<pre class="mermaid">flowchart LR\n  A --&gt; B</pre>', html)
        self.assertTrue(self.page.mermaid)

    def test_a_list_with_a_continuation_line(self):
        html = self.page.render(["- one", "  more", "- two"])
        self.assertEqual(html, "<ul><li>one more</li><li>two</li></ul>")

    def test_a_heading_inside_code_does_not_split_a_section(self):
        parts = build_site.sections("## A\n```text\n## T01\n```\n## B\n")
        self.assertEqual([t for t, _ in parts], [None, "A", "B"])


class Site(unittest.TestCase):
    """The whole site, built from the repository as it is."""

    @classmethod
    def setUpClass(cls):
        cls.out = Path(tempfile.mkdtemp()) / "site"
        cls.b = build_site.Builder(ROOT, cls.out).build()
        cls.pages = sorted(cls.out.rglob("*.html"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.out.parent)

    def test_the_pages(self):
        names = {p.relative_to(self.out).as_posix() for p in self.pages}
        for name in ("index.html", "install/index.html", "examples/index.html", "manual/index.html",
                     "showcases/index.html", "demo/index.html", "manual/optical-atlas/index.html",
                     "manual/camera-diagrams/index.html", "privacy/index.html", "terms/index.html"):
            self.assertIn(name, names)
        parts = [n for n in names if re.match(r"manual/\d\d-", n)]
        manual = (ROOT / "docs/manual/README.md").read_text(encoding="utf-8")
        self.assertEqual(len(parts), len(re.findall(r"^## Part \d+ — ", manual, re.M)))
        showcases = [p for p in (ROOT / "docs/showcases").glob("*.md") if p.name != "README.md"]
        for p in showcases:
            self.assertIn(f"showcases/{p.stem}/index.html", names)

    def test_the_version_is_the_changelogs(self):
        home = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertIn(f"v{build_site.version()}", home)
        self.assertNotIn("{{", home)

    def test_the_install_page_is_the_readmes_quick_start(self):
        quick = build_site.section((ROOT / "README.md").read_text(encoding="utf-8"), "Quick start")
        page = (self.out / "install/index.html").read_text(encoding="utf-8")
        home = (self.out / "index.html").read_text(encoding="utf-8")
        start = quick.index("```bash")
        block = quick[start + 1:quick.index("```", start + 1)]
        self.assertTrue(block)
        for line in block:
            self.assertIn(html.escape(line, quote=False), page)
            self.assertIn(html.escape(line, quote=False), home)

    def test_every_link_and_image_on_the_site_resolves(self):
        broken = []
        for page in self.pages:
            text = page.read_text(encoding="utf-8")
            for url in re.findall(r'\b(?:href|src|poster)="([^"]*)"', text):
                if re.match(r"^[a-z][a-z0-9+.-]*:", url, re.I):
                    continue
                path, _, frag = url.partition("#")
                target = page.parent / path if path else page
                if target.is_dir():
                    target = target / "index.html"
                if not target.is_file():
                    broken.append(f"{page.relative_to(self.out)}: {url}")
                elif frag and frag != "top" and target.suffix == ".html" and \
                        f'id="{frag}"' not in target.read_text(encoding="utf-8"):
                    broken.append(f"{page.relative_to(self.out)}: {url} (no such anchor)")
        self.assertEqual(broken, [])

    def test_links_to_github_point_at_files_that_exist(self):
        missing = set()
        for page in self.pages:
            for kind, path in re.findall(r'https://github\.com/rniedson/hfd/(blob|tree)/main/([^"#]+)',
                                         page.read_text(encoding="utf-8")):
                if not (ROOT / path).exists():
                    missing.add(path)
        self.assertEqual(missing, set())


if __name__ == "__main__":
    unittest.main()
