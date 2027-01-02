from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from staticnest.icons import render_icon
from staticnest.markdown import render_card, render_markdown
from staticnest.site import NavNode, build_site, render_staticnest_nav_html


class SidebarTests(unittest.TestCase):
    def test_top_level_group_is_a_dropdown(self) -> None:
        root = NavNode(key="root", title="root", children=[
            NavNode(key="g", title="Start", children=[NavNode(key="p", title="Install", url="/install/")]),
        ])
        html = render_staticnest_nav_html(root, "/install/")
        self.assertIn('<details class="docs-nav-folder" open>', html)
        self.assertIn('aria-current="page"', html)
        self.assertIn('<details class="docs-nav-folder">', render_staticnest_nav_html(root, "/"))

    def test_linked_group_keeps_its_children(self) -> None:
        root = NavNode(key="root", title="root", children=[
            NavNode(key="g", title="Guides", url="/guides/", children=[
                NavNode(key="p", title="Install", url="/guides/install/"),
            ]),
        ])
        html = render_staticnest_nav_html(root, "/")
        self.assertIn('href="/guides/"', html)
        self.assertIn('href="/guides/install/"', html)

    def test_nested_group_opens_only_for_the_current_page(self) -> None:
        root = NavNode(key="root", title="root", children=[
            NavNode(key="s", title="Section", children=[
                NavNode(key="f", title="Folder", children=[NavNode(key="p", title="Page", url="/page/")]),
            ]),
        ])
        self.assertIn('<details class="docs-nav-folder" open>', render_staticnest_nav_html(root, "/page/"))
        self.assertIn('<details class="docs-nav-folder">', render_staticnest_nav_html(root, "/other/"))

    def test_empty_group_is_skipped(self) -> None:
        root = NavNode(key="root", title="root", children=[NavNode(key="g", title="Empty")])
        self.assertEqual(render_staticnest_nav_html(root, "/"), "")


class IconTests(unittest.TestCase):
    def test_known_icon_renders_svg(self) -> None:
        self.assertTrue(render_icon("rocket").startswith('<svg aria-hidden="true"'))

    def test_unknown_icon_lists_available_names(self) -> None:
        with self.assertRaisesRegex(ValueError, "Available icons: .*rocket"):
            render_icon("nope")

    def test_card_accepts_icon_name_or_text(self) -> None:
        self.assertIn("lucide-rocket", render_card({"title": "Go", "icon": "rocket"}))
        self.assertIn('<span class="card-icon">Hi</span>', render_card({"title": "Go", "icon": "Hi"}))


class PreviewTests(unittest.TestCase):
    def test_preview_shows_result_and_source(self) -> None:
        html = render_markdown(
            "::::preview\n:::badges\n::badge label=\"New\" type=\"success\"\n:::\n::::\n\nAfter **box**."
        ).html
        self.assertIn('<span class="badge badge-success">New</span>', html)
        self.assertIn("::badge label=", html)
        self.assertNotIn("::::", html)
        self.assertIn("After <strong>box</strong>.", html)

    def test_preview_source_keeps_code_fences(self) -> None:
        html = render_markdown("::::preview\n```python\nx = 1\n\ny = 2\n```\n::::\n\n## Next\n").html
        self.assertEqual(html.count('class="code-block"'), 2)
        self.assertIn("&#96;&#96;&#96;", html)
        self.assertIn('id="next"', html)

    def test_nested_folders_start_open(self) -> None:
        html = render_markdown(":::files\na/\n    b/\n        c.txt\n:::").html
        self.assertEqual(html.count(" open>"), 2)


class SiteFeatureTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "content").mkdir()
        (self.root / "content" / "guide.md").write_text("# Guide\n\nHello.\n")
        self.config = 'title = "Docs"\nbase_url = "/docs/"\n'

    def build(self, extra: str = "") -> Path:
        (self.root / "site.toml").write_text(self.config + extra)
        return build_site(self.root / "site.toml").config.output_dir

    def git(self, *args: str) -> None:
        env = {**os.environ, "GIT_AUTHOR_DATE": "2026-03-04T12:00:00Z", "GIT_COMMITTER_DATE": "2026-03-04T12:00:00Z"}
        identity = ["-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", *identity, *args], cwd=self.root, check=True, capture_output=True, env=env)

    def write_home(self, link: str) -> None:
        (self.root / "content" / "index.md").write_text(
            "---\ntitle: Docs\nlayout: home\nheadline: Hello <you>\ninstall: pip install x\n"
            f"actions:\n  - title: Start\n    link: {link}\n---\n\n# Docs\n"
        )

    def test_home_layout(self) -> None:
        self.write_home("guide.md")
        html = (self.build() / "index.html").read_text()
        self.assertIn('<h1 class="docs-hero-title">Hello &lt;you&gt;</h1>', html)
        self.assertIn('class="docs-hero-action" href="/docs/guide/"', html)
        self.assertIn("<code>pip install x</code>", html)
        self.assertNotIn('class="docs-toc"', html)
        self.assertNotIn("data-copy-markdown=", html)

    def test_home_action_to_missing_page_fails(self) -> None:
        self.write_home("nope.md")
        with self.assertRaisesRegex(ValueError, "missing page: nope.md"):
            self.build()

    def test_logo_is_copied_and_shown(self) -> None:
        (self.root / "mark.svg").write_text("<svg/>")
        dist = self.build('[brand]\nlogo = "mark.svg"\nlogo_dark = "https://example.com/d.png"\n')
        html = (dist / "guide" / "index.html").read_text()
        self.assertTrue((dist / "assets" / "img" / "logo.svg").exists())
        self.assertIn('src="/docs/assets/img/logo.svg"', html)
        self.assertIn('src="https://example.com/d.png"', html)
        with self.assertRaisesRegex(ValueError, "Logo file not found"):
            self.build('[brand]\nlogo = "nope.svg"\n')

    def test_selected_text_can_open_a_github_issue(self) -> None:
        self.config += 'nav_file = "nav.yml"\n'
        nav = "- page: guide.md\n- issues:\n    title: Issues\n    link: {}\n"
        (self.root / "nav.yml").write_text(nav.format("https://github.com/acme/docs/issues"))
        dist = self.build()
        link = 'href="https://github.com/acme/docs/issues/new"'
        self.assertIn(link, (dist / "guide" / "index.html").read_text())
        self.assertNotIn("data-quote-issue", (dist / "404.html").read_text())
        self.config += "selection_feedback = false\n"
        self.assertNotIn(link, (self.build() / "guide" / "index.html").read_text())
        self.config = self.config.replace("selection_feedback = false\n", "")
        (self.root / "nav.yml").write_text(nav.format("https://example.com/help"))
        self.assertNotIn("data-quote-issue", (self.build() / "guide" / "index.html").read_text())

    def test_public_urls_do_not_repeat_the_base_path(self) -> None:
        for site_url in ("https://example.com/docs", "https://example.com/docs/", "https://example.com"):
            (self.root / "site.toml").write_text(f'{self.config}site_url = "{site_url}"\n')
            dist = build_site(self.root / "site.toml").config.output_dir
            self.assertIn("<loc>https://example.com/docs/guide/</loc>", (dist / "sitemap.xml").read_text())
            self.assertIn(
                '<link rel="canonical" href="https://example.com/docs/guide/" />',
                (dist / "guide" / "index.html").read_text(),
            )

    def test_last_updated_comes_from_git(self) -> None:
        self.assertNotIn("Last updated", (self.build() / "guide" / "index.html").read_text())
        self.git("init")
        self.git("add", "content")
        self.git("commit", "-m", "docs")
        self.assertIn(
            '<time datetime="2026-03-04">March 4, 2026</time>', (self.build() / "guide" / "index.html").read_text()
        )
        self.config += "last_updated = false\n"
        self.assertNotIn("Last updated", (self.build() / "guide" / "index.html").read_text())


class DetailsTests(unittest.TestCase):
    def test_details_get_unique_linkable_ids(self) -> None:
        block = "/// details | Why `this`?\nBody\n///\n\n"
        html = render_markdown(f"# Page\n\n## Why this\n\n{block}{block}").html
        self.assertIn('<details id="why-this-2">', html)
        self.assertIn('<details id="why-this-3">', html)
        self.assertIn('data-heading-anchor="why-this-2"', html)

    def test_open_state_and_file_trees_are_preserved(self) -> None:
        html = render_markdown("/// details | Q\n    open: true\nBody\n///\n\n:::files\nsrc/\n    a.py\n:::\n").html
        self.assertIn('<details id="q" open', html)
        self.assertEqual(html.count("details-anchor"), 1)


class PageLayoutTests(unittest.TestCase):
    def test_accent_assets_and_markdown_link(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "content" / "guides").mkdir(parents=True)
            (root / "content" / "guides" / "install.md").write_text("# Install\n\nSteps.\n")
            (root / "site.toml").write_text(
                'title = "Docs"\nbase_url = "/docs/"\n[brand]\naccent = "#ff0000"\n'
            )
            dist = build_site(root / "site.toml").config.output_dir
            html = (dist / "guides" / "install" / "index.html").read_text()
            self.assertIn("--theme-accent: #ff0000", html)
            self.assertIn('data-copy-markdown="/docs/llms-pages/guides-install.md"', html)
            self.assertTrue((dist / "llms-pages" / "guides-install.md").exists())
            self.assertTrue((dist / "assets" / "css" / "theme.css").exists())
            self.assertNotIn("data-copy-markdown=", (dist / "404.html").read_text())

    def test_shared_assets_and_page_specific_scripts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "content").mkdir()
            (root / "content" / "index.md").write_text("# Home\n\nHello.\n")
            (root / "content" / "chart.md").write_text("# Chart\n\n```mermaid\ngraph TD; A-->B\n```\n")
            (root / "site.toml").write_text('title = "Docs"\nbase_url = "/docs/"\n')
            dist = build_site(root / "site.toml").config.output_dir
            home = (dist / "index.html").read_text()
            self.assertRegex(home, r'src="/docs/assets/docs\.js\?v=[0-9a-f]{10}" defer')
            self.assertTrue((dist / "assets" / "docs.js").exists())
            self.assertNotIn("cdn.jsdelivr.net", home)
            self.assertIn("cdn.jsdelivr.net", (dist / "chart" / "index.html").read_text())
            self.assertIn('"href_matches": "/docs/*"', home)

            build_site(root / "site.toml", live_reload=True)
            self.assertNotIn("speculationrules", (dist / "index.html").read_text())


if __name__ == "__main__":
    unittest.main()
