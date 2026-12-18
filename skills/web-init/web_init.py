#!/usr/bin/env python3
"""SDLC.AI web-init generator: scaffold a minimal buildable + deployable web.

Generates, into a project root, a dependency-free static web scaffold:
  - package.json            (npm run build -> static site in dist/)
  - scripts/build.mjs       (copies public/ -> dist/, no dependencies)
  - public/index.html       (temporary landing page: domain in <h1>, SDLC AI
                             text + badge, project language, responsive, a11y)
  - .gitignore              (appends dist/ and node_modules/, keeps existing rules)
  - wrangler.json           (only for --deploy cloudflare; Workers Static Assets
                             with a separate preview env, or Pages)

Nothing is assumed: --domain is required (never invent one). The scaffold is
non-destructive and idempotent: existing files are kept (use --force to
overwrite), and .gitignore lines are appended only if missing. This distinguishes
a new web from onboarding an existing project.

Usage:
  python3 skills/web-init/web_init.py --root <project> --domain example.cz \
      [--lang cs] [--deploy cloudflare|docker|none] [--cf-type workers|pages] \
      [--name <worker/project name>] [--compat-date YYYY-MM-DD] [--force]

Exit code: 0 on success, 2 on bad invocation. Reads template files only; writes
into --root; never connects to the network.
"""
from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import sys

TEMPLATES_SUBDIR = os.path.join("templates", "web-init")

TAGLINES = {
    "cs": "Ve výstavbě pomocí technologie/metodiky SDLC AI",
    "en": "Under construction with SDLC AI technology/methodology",
}
ARIA = {
    "cs": "více informací",
    "en": "learn more",
}


def repo_root_from_here() -> str:
    # skills/web-init/web_init.py -> repo root is two levels up.
    return os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))


def default_name(root: str, domain: str) -> str:
    base = os.path.basename(os.path.abspath(root)) or domain
    slug = re.sub(r"[^a-z0-9-]+", "-", base.lower()).strip("-")
    return slug or re.sub(r"[^a-z0-9-]+", "-", domain.lower()).strip("-") or "site"


def read_template(templates_dir: str, name: str) -> str:
    with open(os.path.join(templates_dir, name), encoding="utf-8") as handle:
        return handle.read()


def json_escape(value: str) -> str:
    # Inner of a JSON string (no surrounding quotes), safe inside "__TOKEN__".
    return json.dumps(value)[1:-1]


def write_file(path: str, content: str, force: bool, report: list) -> None:
    rel = path
    if os.path.exists(path) and not force:
        report.append(("skip", rel))
        return
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(content)
    report.append(("write", rel))


def append_gitignore(root: str, templates_dir: str, report: list) -> None:
    path = os.path.join(root, ".gitignore")
    wanted = [
        line.rstrip("\n")
        for line in read_template(templates_dir, "gitignore.append").splitlines()
        if line.strip()
    ]
    existing = ""
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as handle:
            existing = handle.read()
    present = {line.strip() for line in existing.splitlines()}
    missing = [line for line in wanted if line.strip() not in present]
    if not missing:
        report.append(("skip", path))
        return
    block = ""
    if existing and not existing.endswith("\n"):
        block += "\n"
    if existing.strip():
        block += "\n"
    block += "\n".join(missing) + "\n"
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(block)
    report.append(("append", path))


def generate(
    root: str,
    domain: str,
    lang: str = "en",
    deploy: str = "none",
    cf_type: str = "workers",
    name: str = "",
    compat_date: str = "",
    templates_dir: str = "",
    force: bool = False,
) -> list:
    if not domain or not domain.strip():
        raise ValueError("domain is required and must not be guessed")
    domain = domain.strip()
    lang = (lang or "en").strip() or "en"
    name = name or default_name(root, domain)
    compat_date = compat_date or datetime.date.today().isoformat()
    templates_dir = templates_dir or os.path.join(repo_root_from_here(), TEMPLATES_SUBDIR)
    tagline = TAGLINES.get(lang, TAGLINES["en"])
    aria = ARIA.get(lang, ARIA["en"])

    report: list = []

    # package.json
    pkg = read_template(templates_dir, "package.json").replace("__NAME__", json_escape(name))
    json.loads(pkg)  # validate
    write_file(os.path.join(root, "package.json"), pkg, force, report)

    # scripts/build.mjs
    build = read_template(templates_dir, os.path.join("scripts", "build.mjs"))
    write_file(os.path.join(root, "scripts", "build.mjs"), build, force, report)

    # public/index.html
    index = read_template(templates_dir, os.path.join("public", "index.html"))
    index = (
        index.replace("__LANG__", html.escape(lang, quote=True))
        .replace("__TAGLINE__", html.escape(tagline))
        .replace("__ARIA__", html.escape(aria))
        .replace("__DOMAIN__", html.escape(domain))
    )
    write_file(os.path.join(root, "public", "index.html"), index, force, report)

    # .gitignore (append, idempotent)
    append_gitignore(root, templates_dir, report)

    # wrangler.json only for cloudflare
    if deploy == "cloudflare":
        tpl = "wrangler.pages.json" if cf_type == "pages" else "wrangler.workers.json"
        wr = (
            read_template(templates_dir, tpl)
            .replace("__NAME__", json_escape(name))
            .replace("__COMPAT_DATE__", json_escape(compat_date))
            .replace("__DOMAIN__", json_escape(domain))
        )
        json.loads(wr)  # validate
        write_file(os.path.join(root, "wrangler.json"), wr, force, report)

    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="SDLC.AI web-init generator")
    parser.add_argument("--root", default=".", help="project root (default: current dir)")
    parser.add_argument("--domain", required=True, help="main project domain, e.g. example.cz (never invented)")
    parser.add_argument("--lang", default="en", help="project language for <html lang> and the landing text")
    parser.add_argument("--deploy", default="none", choices=["none", "cloudflare", "docker"], help="deploy provider")
    parser.add_argument("--cf-type", default="workers", choices=["workers", "pages"], help="Cloudflare type (only with --deploy cloudflare)")
    parser.add_argument("--name", default="", help="worker/project name (default: derived from the root folder)")
    parser.add_argument("--compat-date", default="", help="Cloudflare compatibility_date (default: today)")
    parser.add_argument("--templates", default="", help="templates/web-init directory (default: alongside this repo)")
    parser.add_argument("--force", action="store_true", help="overwrite existing files (default: keep them)")
    args = parser.parse_args()

    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        print("Root does not exist: %s" % root, file=sys.stderr)
        return 2
    try:
        report = generate(
            root=root,
            domain=args.domain,
            lang=args.lang,
            deploy=args.deploy,
            cf_type=args.cf_type,
            name=args.name,
            compat_date=args.compat_date,
            templates_dir=args.templates,
            force=args.force,
        )
    except ValueError as exc:
        print("web-init: %s" % exc, file=sys.stderr)
        return 2

    for action, path in report:
        print("%-7s %s" % (action, os.path.relpath(path, root)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
