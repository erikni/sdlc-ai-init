#!/usr/bin/env python3
"""Tests for the SDLC.AI web-init generator and the generated build.

Run: python3 skills/web-init/test_web_init.py
Stdlib only. The npm-build test is skipped when Node.js is not on PATH.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import web_init  # noqa: E402

LIGHT_BADGE = "https://sdlcai.dev/badges/sdlc-ai-build-c.svg"
DARK_BADGE = "https://sdlcai.dev/badges/sdlc-ai-build-c-dark.svg"


class WebInitTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="web-init-")
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

    def read(self, rel):
        with open(os.path.join(self.root, rel), encoding="utf-8") as handle:
            return handle.read()

    def gen(self, **kw):
        kw.setdefault("domain", "example.cz")
        return web_init.generate(root=self.root, **kw)

    # --- AC-2: landing page content ---
    def test_landing_page_content(self):
        self.gen(lang="cs")
        html_text = self.read("public/index.html")
        self.assertIn('<html lang="cs">', html_text)
        self.assertIn("<h1>example.cz</h1>", html_text)
        self.assertIn("Ve výstavbě pomocí technologie/metodiky SDLC AI", html_text)
        self.assertIn('name="viewport"', html_text)  # responsive
        self.assertIn('aria-label="SDLC AI', html_text)  # accessibility

    # --- AC-7: badge, both variants, link, alt ---
    def test_badge(self):
        self.gen()
        html_text = self.read("public/index.html")
        self.assertIn(LIGHT_BADGE, html_text)
        self.assertIn(DARK_BADGE, html_text)
        self.assertIn('media="(prefers-color-scheme: dark)"', html_text)
        self.assertIn('alt="Built with SDLC AI"', html_text)
        self.assertIn('href="https://sdlcai.dev/"', html_text)

    def test_domain_is_html_escaped(self):
        self.gen(domain="a&b.example")
        html_text = self.read("public/index.html")
        self.assertIn("<h1>a&amp;b.example</h1>", html_text)
        self.assertNotIn("<h1>a&b.example</h1>", html_text)

    # --- AC-3: .gitignore has dist/, keeps existing rules ---
    def test_gitignore_appends_and_keeps(self):
        with open(os.path.join(self.root, ".gitignore"), "w", encoding="utf-8") as handle:
            handle.write("# existing\n*.log\n")
        self.gen()
        gi = self.read(".gitignore")
        self.assertIn("*.log", gi)  # kept
        self.assertIn("dist/", gi)  # added
        self.assertIn("node_modules/", gi)

    def test_gitignore_idempotent(self):
        self.gen()
        first = self.read(".gitignore")
        self.gen()  # run again
        self.assertEqual(first, self.read(".gitignore"))
        self.assertEqual(first.count("dist/"), 1)

    # --- AC-4: wrangler only for cloudflare, with separate preview ---
    def test_no_wrangler_without_cloudflare(self):
        self.gen(deploy="none")
        self.assertFalse(os.path.exists(os.path.join(self.root, "wrangler.json")))
        self.gen(deploy="docker", force=True)
        self.assertFalse(os.path.exists(os.path.join(self.root, "wrangler.json")))

    def test_wrangler_workers_preview_isolated_from_prod(self):
        self.gen(deploy="cloudflare", cf_type="workers")
        cfg = json.loads(self.read("wrangler.json"))
        self.assertEqual(cfg["assets"]["directory"], "./dist")
        # production custom domain
        self.assertEqual(cfg["routes"], [{"pattern": "example.cz", "custom_domain": True}])
        # preview must NOT touch the production domain
        preview = cfg["env"]["preview"]
        self.assertEqual(preview["routes"], [])
        self.assertTrue(preview["workers_dev"])
        self.assertEqual(preview["assets"]["directory"], "./dist")
        self.assertNotEqual(preview["name"], cfg["name"])

    def test_wrangler_pages(self):
        self.gen(deploy="cloudflare", cf_type="pages")
        cfg = json.loads(self.read("wrangler.json"))
        self.assertEqual(cfg["pages_build_output_dir"], "./dist")
        self.assertNotIn("routes", cfg)

    # --- AC-5: non-destructive + idempotent ---
    def test_nondestructive(self):
        os.makedirs(os.path.join(self.root, "public"))
        with open(os.path.join(self.root, "public/index.html"), "w", encoding="utf-8") as handle:
            handle.write("<!-- mine -->")
        with open(os.path.join(self.root, "package.json"), "w", encoding="utf-8") as handle:
            handle.write('{"name":"mine"}')
        self.gen()
        self.assertEqual(self.read("public/index.html"), "<!-- mine -->")
        self.assertEqual(json.loads(self.read("package.json"))["name"], "mine")

    def test_force_overwrites(self):
        os.makedirs(os.path.join(self.root, "public"))
        with open(os.path.join(self.root, "public/index.html"), "w", encoding="utf-8") as handle:
            handle.write("<!-- mine -->")
        self.gen(force=True)
        self.assertIn("<h1>example.cz</h1>", self.read("public/index.html"))

    def test_requires_domain(self):
        with self.assertRaises(ValueError):
            web_init.generate(root=self.root, domain="")

    # --- AC-1: npm run build produces dist/index.html ---
    def test_build_produces_dist(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node not available")
        self.gen(lang="cs")
        proc = subprocess.run(
            [node, os.path.join(self.root, "scripts", "build.mjs")],
            cwd=self.root, capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        dist_index = os.path.join(self.root, "dist", "index.html")
        self.assertTrue(os.path.isfile(dist_index))
        with open(dist_index, encoding="utf-8") as handle:
            self.assertIn("<h1>example.cz</h1>", handle.read())


if __name__ == "__main__":
    unittest.main(verbosity=2)
