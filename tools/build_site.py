#!/usr/bin/env python3
"""Build the GitHub Pages site from the repository's own Markdown (#72).

    python3 tools/build_site.py --out _site

Nothing on the site is written twice: the install guide is the README's Quick start, the examples are
docs/examples.md, the manual is docs/manual/README.md cut into one page per part, the showcases and the demo are their
own files, and the version comes from CHANGELOG.md. website/ holds only the landing page and the stylesheet. Every
image or video a page uses is copied next to it; a link to any other file of the repository goes to that file on
GitHub.

Standard library only. The Markdown it reads is the subset these files use: headings, paragraphs, lists, block
quotes, tables, fenced code (mermaid included), inline code, emphasis, links, images and inline HTML.
"""
import argparse
import html
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/rniedson/hfd"
BLOB = f"{REPO}/blob/main/"
TREE = f"{REPO}/tree/main/"
MEDIA = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".mp4"}
MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@10.9.3/dist/mermaid.esm.min.mjs"
NAV = [("install/", "Install"), ("manual/", "Manual"), ("examples/", "Examples"), ("showcases/", "Showcases"),
       ("demo/", "Demo")]
ATTACHMENT = re.compile(r"^https://github\.com/user-attachments/assets/[0-9a-f-]+$")


# ----------------------------------------------------------------------------------------------------- the sources

def version(root=ROOT):
    """The latest released version: the first '## [x.y.z]' heading of CHANGELOG.md."""
    m = re.search(r"^## \[(\d+\.\d+\.\d+)\]", (root / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    if not m:
        raise SystemExit("CHANGELOG.md: no '## [x.y.z]' heading")
    return m.group(1)


def slug(text):
    """GitHub's heading anchor: lower case, punctuation dropped, each space a hyphen ('A — B' gives 'a--b')."""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[`*_\[\]()]", "", text).strip().lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def sections(text, level=2):
    """Split Markdown at its headings of one level, outside fenced code: [(title or None, lines)]."""
    out, title, lines, fence = [], None, [], False
    mark = "#" * level + " "
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        if not fence and line.startswith(mark):
            out.append((title, lines))
            title, lines = line[len(mark):].strip(), []
        else:
            lines.append(line)
    out.append((title, lines))
    return out


def section(text, title):
    for t, lines in sections(text):
        if t == title:
            return lines
    raise SystemExit(f"README.md: no '## {title}' section")


# ----------------------------------------------------------------------------------------------------- Markdown

INLINE_TAGS = re.compile(r"</?(?:a|b|br|code|em|i|img|kbd|p|span|strong|sub|sup|div|video|source)\b[^<>]*>", re.I)
BLOCK_HTML = re.compile(r"^\s*</?(?:div|p|img|video|br|table|details|summary|picture)\b", re.I)


class Page:
    """One output page: where it is in the site, which source it comes from, and how links leave it."""

    def __init__(self, builder, out_path, source, title):
        self.b, self.out_path, self.source, self.title = builder, out_path, source, title
        self.mermaid = False

    def rel(self, site_path):
        """A site path (from the site's root) as a link from this page."""
        here = os.path.dirname(self.out_path) or "."
        target = site_path.rstrip("/") or "."
        r = os.path.relpath(target, here)
        if site_path.endswith("/"):
            r = "./" if r == "." else r + "/"
        return r

    def url(self, href, image=False):
        """Where a link or image of the source goes on the site."""
        if not href or re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I) or href.startswith("//"):
            return href
        path, _, frag = href.partition("#")
        if not path:
            return self.b.anchor(self, frag)
        repo_path = os.path.normpath(os.path.join(os.path.dirname(self.source), path)).replace(os.sep, "/")
        if repo_path.startswith(".."):
            return href
        target = self.b.page_for(repo_path, frag)
        if target:
            return self.rel(target)
        if Path(repo_path).suffix.lower() in MEDIA and (self.b.root / repo_path).is_file():
            return self.rel(self.b.copy_media(repo_path))
        base = TREE if (self.b.root / repo_path).is_dir() else BLOB
        return base + repo_path + (f"#{frag}" if frag else "")

    # -- inline

    def inline(self, text):
        keep = []

        def stash(s):
            keep.append(s)
            return f"\x00{len(keep) - 1}\x00"

        text = re.sub(r"`([^`]+)`", lambda m: stash(f"<code>{html.escape(m.group(1), quote=False)}</code>"), text)
        text = INLINE_TAGS.sub(lambda m: stash(self.fix_tag(m.group(0))), text)
        text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", lambda m: stash(
            f'<img src="{html.escape(self.url(m.group(2), True))}" alt="{html.escape(m.group(1))}" loading="lazy">'),
            text)
        text = html.escape(text, quote=False)

        def link(m):
            href = html.unescape(m.group(2))
            return f'<a href="{html.escape(self.url(href))}">{m.group(1)}</a>'

        text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
        text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
        text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
        while "\x00" in text:
            text = re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], text)
        return text

    def fix_tag(self, tag):
        """Inline HTML from the source: its src and href point at the site, and fixed widths give way to the CSS."""
        def attr(m):
            name, quote, value = m.group(1), m.group(2), m.group(3)
            return f'{name}={quote}{html.escape(self.url(html.unescape(value), name.lower() == "src"))}{quote}'

        tag = re.sub(r"\b(src|href|poster)=(\")([^\"]*)\"", attr, tag)
        tag = re.sub(r"\s(width|height|align)=\"[^\"]*\"", "", tag)
        if tag.lower().startswith("<img") and "loading=" not in tag:
            tag = tag[:4] + ' loading="lazy"' + tag[4:]
        return tag

    # -- blocks

    def render(self, lines, shift=0):
        out, i, n = [], 0, len(lines)
        while i < n:
            line = lines[i]
            s = line.strip()
            if not s:
                i += 1
            elif s.startswith("```"):
                lang = s[3:].strip()
                j = i + 1
                body = []
                while j < n and not lines[j].strip().startswith("```"):
                    body.append(lines[j])
                    j += 1
                code = "\n".join(body).strip("\n")
                if lang == "mermaid":
                    self.mermaid = True
                    code = "\n".join(l for l in code.splitlines() if l.strip())
                    out.append(f'<pre class="mermaid">{html.escape(code, quote=False)}</pre>')
                else:
                    cls = f' class="language-{html.escape(lang)}"' if lang else ""
                    out.append(f"<pre><code{cls}>{html.escape(code, quote=False)}</code></pre>")
                i = j + 1
            elif re.match(r"^#{1,6} ", s):
                level = min(6, max(1, len(s) - len(s.lstrip("#")) + shift))
                title = s.lstrip("#").strip()
                out.append(f'<h{level} id="{slug(title)}">{self.inline(title)}</h{level}>')
                i += 1
            elif re.match(r"^(-{3,}|\*{3,})$", s):
                out.append("<hr>")
                i += 1
            elif s.startswith(">"):
                body = []
                while i < n and lines[i].strip().startswith(">"):
                    body.append(re.sub(r"^\s*> ?", "", lines[i]))
                    i += 1
                out.append(f"<blockquote>{self.render(body, shift)}</blockquote>")
            elif s.startswith("|") and i + 1 < n and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
                rows = []
                while i < n and lines[i].strip().startswith("|"):
                    rows.append(lines[i])
                    i += 1
                out.append(self.table(rows))
            elif re.match(r"^([-*]|\d+\.) ", s):
                i = self.list_block(lines, i, out, shift)
            elif BLOCK_HTML.match(line):
                out.append(self.inline(line))
                i += 1
            else:
                body = []
                while i < n and lines[i].strip() and not self.starts_block(lines, i):
                    body.append(lines[i].strip())
                    i += 1
                text = " ".join(body)
                if ATTACHMENT.match(text) and self.b.video_for.get(self.source):
                    out.append(self.video(self.b.video_for[self.source]))
                else:
                    out.append(f"<p>{self.inline(text)}</p>")
        return "\n".join(out)

    def starts_block(self, lines, i):
        s = lines[i].strip()
        return (s.startswith(("```", ">", "|")) or bool(re.match(r"^(#{1,6} |[-*] |\d+\. )", s))
                or bool(BLOCK_HTML.match(lines[i])))

    def list_block(self, lines, i, out, shift):
        ordered = bool(re.match(r"^\s*\d+\. ", lines[i]))
        indent = len(lines[i]) - len(lines[i].lstrip())
        items = []
        while i < len(lines):
            line = lines[i]
            m = re.match(r"^(\s*)([-*]|\d+\.) (.*)$", line)
            if m and len(m.group(1)) == indent and bool(re.match(r"\d", m.group(2))) == ordered:
                items.append([m.group(3)])
                i += 1
            elif line.strip() and items and len(line) - len(line.lstrip()) > indent:
                items[-1].append(line[indent + 2:] if line[:indent + 2].strip() == "" else line.strip())
                i += 1
            elif not line.strip() and i + 1 < len(lines) and items and (
                    len(lines[i + 1]) - len(lines[i + 1].lstrip()) > indent):
                items[-1].append("")
                i += 1
            else:
                break
        tag = "ol" if ordered else "ul"
        parts = []
        for item in items:
            head, rest = [], []
            for k, l in enumerate(item):
                if re.match(r"^\s*([-*]|\d+\.) ", l) or not l.strip() or l.lstrip().startswith("```"):
                    rest = item[k:]
                    break
                head.append(l.strip())
            body = self.inline(" ".join(head))
            if rest:
                body += self.render(rest, shift)
            parts.append(f"<li>{body}</li>")
        out.append(f"<{tag}>{''.join(parts)}</{tag}>")
        return i

    def table(self, rows):
        def cells(row):
            row = row.strip()
            if row.startswith("|"):
                row = row[1:]
            if row.endswith("|"):
                row = row[:-1]
            return [c.strip() for c in re.split(r"(?<!\\)\|", row)]

        head, align, body = cells(rows[0]), cells(rows[1]), [cells(r) for r in rows[2:]]
        if not any(head):
            tiles = "".join(f'<figure class="tile">{self.inline(c)}</figure>' for r in body for c in r if c)
            return f'<div class="gallery">{tiles}</div>'

        def style(k):
            a = align[k] if k < len(align) else ""
            if a.startswith(":") and a.endswith(":"):
                return ' class="center"'
            return ' class="right"' if a.endswith(":") else ""

        th = "".join(f"<th{style(k)}>{self.inline(c)}</th>" for k, c in enumerate(head))
        tr = "".join("<tr>" + "".join(f"<td{style(k)}>{self.inline(c)}</td>" for k, c in enumerate(r)) + "</tr>"
                     for r in body)
        return f'<div class="table"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'

    def video(self, repo_path):
        src = self.rel(self.b.copy_media(repo_path))
        poster = repo_path.rsplit(".", 1)[0] + ".jpg"
        p = f' poster="{self.rel(self.b.copy_media(poster))}"' if (self.b.root / poster).is_file() else ""
        return f'<video class="demo" controls preload="none" playsinline{p} src="{src}"></video>'


# ----------------------------------------------------------------------------------------------------- the site

class Builder:
    def __init__(self, root, out):
        self.root, self.out = Path(root), Path(out)
        self.version = version(self.root)
        self.pages = {}         # repo path of a whole-file source -> site path
        self.anchors = {}       # (repo path, anchor) -> site path with the anchor
        self.copied = set()
        self.video_for = {"docs/demo/README.md": "docs/demo/kung-fu-vs-robot-clone.mp4"}
        self.readme_sections = {}

    def page_for(self, repo_path, frag):
        if frag and (repo_path, frag) in self.anchors:
            return self.anchors[(repo_path, frag)]
        if repo_path in self.pages:
            return self.pages[repo_path] + (f"#{frag}" if frag else "")
        return None

    def anchor(self, page, frag):
        hit = self.anchors.get((page.source, frag))
        if hit:
            target, _, f = hit.partition("#")
            if target == page.out_path.rsplit("index.html", 1)[0]:
                return f"#{f}" if f else "#top"
            return page.rel(target) + (f"#{f}" if f else "")
        if page.source == "README.md":
            return f"{REPO}#{frag}"
        return f"#{frag}"

    def copy_media(self, repo_path):
        site = "media/" + repo_path
        if site not in self.copied:
            dest = self.out / site
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.root / repo_path, dest)
            self.copied.add(site)
        return site

    # -- the plan of pages: every source and every anchor is known before any page is rendered

    def plan(self):
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.readme_sections["install/"] = ("Quick start", section(readme, "Quick start"))
        self.anchors[("README.md", slug("Quick start"))] = "install/"
        self.pages["docs/examples.md"] = "examples/"
        manual = (self.root / "docs/manual/README.md").read_text(encoding="utf-8")
        self.manual_parts = []
        for title, lines in sections(manual)[1:]:
            if title == "License and origin" or title == "How to read each part":
                continue
            m = re.match(r"Part (\d+) — (.*)", title)
            name = f"{m.group(1)}-{slug(m.group(2))}" if m else slug(title.split(" — ")[0])
            site = f"manual/{name}/"
            self.manual_parts.append((title, site, lines))
            self.anchors[("docs/manual/README.md", slug(title))] = site
        self.pages["docs/manual/README.md"] = "manual/"
        self.anchors[("docs/manual/README.md", "higgsfield-director-pro")] = "manual/"
        self.showcases = sorted(p for p in (self.root / "docs/showcases").glob("*.md") if p.name != "README.md")
        self.pages["docs/showcases/README.md"] = "showcases/"
        for p in self.showcases:
            self.pages[f"docs/showcases/{p.name}"] = f"showcases/{p.stem}/"
        self.pages["docs/demo/README.md"] = "demo/"
        # The policies the plugin directories link to: a plain HTML page each, which their checks can read.
        self.pages["PRIVACY.md"] = "privacy/"
        self.pages["TERMS.md"] = "terms/"

    def build(self):
        if self.out.exists():
            shutil.rmtree(self.out)
        self.out.mkdir(parents=True)
        self.plan()
        shutil.copytree(self.root / "website/assets", self.out / "assets")
        self.landing()
        for site, (title, lines) in self.readme_sections.items():
            heading = "Install" if site == "install/" else title
            page = Page(self, site + "index.html", "README.md", heading)
            intro = INSTALL_INTRO if site == "install/" else ""
            self.write(page, f"<h1>{heading}</h1>{intro}{page.render(lines, shift=-1)}")
        self.markdown_page("docs/examples.md", "examples/index.html")
        self.manual()
        self.markdown_page("docs/showcases/README.md", "showcases/index.html")
        for p in self.showcases:
            self.markdown_page(f"docs/showcases/{p.name}", f"showcases/{p.stem}/index.html")
        self.markdown_page("docs/demo/README.md", "demo/index.html")
        self.markdown_page("PRIVACY.md", "privacy/index.html")
        self.markdown_page("TERMS.md", "terms/index.html")
        (self.out / ".nojekyll").write_text("")
        return self

    def markdown_page(self, source, out_path):
        text = (self.root / source).read_text(encoding="utf-8")
        title = re.search(r"^# (.+)$", text, re.M).group(1)
        page = Page(self, out_path, source, title)
        self.write(page, page.render(text.splitlines()))

    def manual(self):
        src = "docs/manual/README.md"
        text = (self.root / src).read_text(encoding="utf-8")
        parts = dict(sections(text))
        intro = [l if l.startswith(">") else "" for l in sections(text)[0][1] if l.startswith(">") or not l.strip()]
        page = Page(self, "manual/index.html", src, "Illustrated manual")
        body = [f"<h1>Illustrated manual</h1>", page.render(intro),
                "<h2 id=\"how-to-read-each-part\">How to read each part</h2>",
                page.render(parts["How to read each part"]),
                "<h2 id=\"license-and-origin\">License and origin</h2>", page.render(parts["License and origin"])]
        self.write(page, "\n".join(body))
        for k, (title, site, lines) in enumerate(self.manual_parts):
            lines = [l for l in lines if "back to top" not in l]
            page = Page(self, site + "index.html", src, title)
            nav = ['<nav class="pager">']
            if k:
                prev = self.manual_parts[k - 1]
                nav.append(f'<a href="{page.rel(prev[1])}">← {html.escape(prev[0])}</a>')
            nav.append(f'<a href="{page.rel("manual/")}">All parts</a>')
            if k + 1 < len(self.manual_parts):
                nxt = self.manual_parts[k + 1]
                nav.append(f'<a href="{page.rel(nxt[1])}">{html.escape(nxt[0])} →</a>')
            nav.append("</nav>")
            self.write(page, f"<h1>{html.escape(title)}</h1>{page.render(lines)}{''.join(nav)}")

    def landing(self):
        page = Page(self, "index.html", "website/index.html", "Higgsfield Director PRO")
        text = (self.root / "website/index.html").read_text(encoding="utf-8")
        quick = self.readme_sections["install/"][1]
        start = next(k for k, l in enumerate(quick) if l.strip() == "```bash")
        end = next(k for k in range(start + 1, len(quick)) if quick[k].strip() == "```")
        text = text.replace("{{VERSION}}", self.version)
        text = text.replace("{{QUICKSTART}}", html.escape("\n".join(quick[start + 1:end]), quote=False))
        text = text.replace("{{DEMO}}", page.video("docs/demo/kung-fu-vs-robot-clone.mp4"))
        text = text.replace("{{EMBLEM}}", page.rel(self.copy_media("docs/assets/emblem.svg")))
        (self.out / "index.html").write_text(text, encoding="utf-8")

    def write(self, page, body):
        dest = self.out / page.out_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        nav = "".join(f'<a href="{page.rel(p)}">{label}</a>' for p, label in NAV)
        script = (f'<script type="module">import mermaid from "{MERMAID}";'
                  'mermaid.initialize({startOnLoad: true, theme: "dark"});</script>') if page.mermaid else ""
        source = f"{BLOB}{page.source}"
        dest.write_text(TEMPLATE.format(
            title=html.escape(page.title), css=page.rel("assets/site.css"), home=page.rel("./"), nav=nav,
            body=body, version=self.version, source=source, repo=REPO, script=script), encoding="utf-8")


INSTALL_INTRO = """<p class="lead">The README's Quick start, as it is on <code>main</code>. <code>install.sh</code> is
plain bash: it runs on macOS (the system's bash 3.2 included) and on Linux. On Windows it has not been tested; it needs
bash and symbolic links, as in WSL.</p>"""

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Higgsfield Director PRO</title>
<link rel="stylesheet" href="{css}">
</head>
<body id="top">
<header class="site"><div class="bar">
<a class="brand" href="{home}">Higgsfield Director PRO</a>
<nav>{nav}<a href="{repo}">GitHub</a></nav>
</div></header>
<main class="doc">
{body}
</main>
<footer class="site">
<p>Higgsfield Director PRO v{version} · built from <a href="{source}">this page's source</a> on GitHub</p>
<p>Unofficial, independent project, not affiliated with or endorsed by Higgsfield. Code under MIT; the manual's text
and images under CC BY-SA 4.0.</p>
</footer>
{script}
</body>
</html>
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default="_site", help="the folder to write (it is replaced); default _site")
    args = ap.parse_args(argv)
    b = Builder(ROOT, Path(args.out).resolve()).build()
    pages = sum(1 for _ in b.out.rglob("*.html"))
    print(f"ok: {pages} pages and {len(b.copied)} media files in {b.out} (v{b.version})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
