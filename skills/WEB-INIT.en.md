# WEB-INIT – web project scaffold

**Version:** 1.0.0 · **Type:** skill triggered by the onboarding deployment step and on instruction

Generates a minimal, buildable and deployable static-web base for a project set up with SDLC.AI. It extends onboarding (see [ONBOARDING.en.md](ONBOARDING.en.md)) and obeys the binding rules in the root [AGENTS.md](../AGENTS.md) (nothing assumed, consent before change, secrets never in config). It is for the **init repository's templates**, so every web project gets the same base, not a one-off in a single project.

## When it runs

When a project set up with SDLC.AI is a **web** that should build and deploy: during the onboarding deployment step for a new web, or on the instruction "web init" / "scaffold the web". It does not run for a non-web project, and it never overwrites an existing project's files unless asked.

## What it generates

The generator [web-init/web_init.py](web-init/web_init.py) writes, from the templates in [../templates/web-init](../templates/web-init), into the project root:

| File | Purpose |
|---|---|
| `package.json` | `npm run build` produces the static site in `dist/` (dependency-free, no no-op build) |
| `scripts/build.mjs` | copies `public/` → `dist/` using only Node's standard library |
| `public/index.html` | temporary landing page: the project's main domain in `<h1>`, the SDLC AI text and badge, the project language, basic metadata, responsive and accessible |
| `.gitignore` | appends `dist/` and `node_modules/`, keeping existing rules |
| `wrangler.json` | **only** when Cloudflare is chosen: Workers Static Assets with a separate preview environment, or Pages |

Nothing is assumed. The main domain comes from the onboarding inputs (`SITE_URL`); if it is not known, obtain it — do not invent one. The badge, domain and text are escaped when written into HTML.

## Usage

```bash
python3 skills/web-init/web_init.py --root <project> --domain <main-domain> \
    [--lang cs|en] [--deploy cloudflare|docker|none] [--cf-type workers|pages] \
    [--name <worker/project name>] [--force]
```

- `--domain` is required and is never guessed.
- `--deploy cloudflare` also writes `wrangler.json`; `--cf-type workers` (default) or `pages`.
- `--lang` sets `<html lang>` and the landing text (`cs`/`en`).

## New web vs. existing project

The generator is **non-destructive and idempotent**: it keeps any existing `package.json`, `public/index.html` and `wrangler.json`, appends `.gitignore` lines only if missing, and re-running changes nothing. This separates a **new web** (files created) from **onboarding an existing project** (files kept). Use `--force` only to deliberately overwrite.

## Build, preview and deploy

1. **Build:** `npm run build` → the static site in `dist/` (`dist/index.html`).
2. **Local preview:** serve `dist/`, e.g. `python3 -m http.server -d dist 8000`.
3. **Cloudflare preview (never on the production domain):**
   - Workers: `npx wrangler deploy --env preview` → a `*.workers.dev` URL (the preview env has no production route).
   - Pages: `npx wrangler pages deploy dist` → a `*.pages.dev` preview URL.
4. **Cloudflare production:**
   - Workers: `npx wrangler deploy` → the custom domain in `routes`.
   - Pages: `npx wrangler pages deploy dist` (production branch).

In SDLC.AI this deploy is run by the shared workflows, not by hand: the project's `.github/workflows/preview.yml` and `production.yml` callers pass the matching `wrangler_command` (`deploy --env preview` / `deploy` for Workers, `pages deploy dist` for Pages) to the reusable workflows in this repository. After a merge that deploys, wait for the run (at most 5 minutes) and verify the preview / `SITE_URL`.

Secrets (`CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`) live in the repository secrets, never in `wrangler.json`.

## Tests

[web-init/test_web_init.py](web-init/test_web_init.py) checks generation (landing content, badge variants, HTML escaping, `.gitignore`, wrangler preview isolation, non-destructive and idempotent behaviour) and, when Node.js is present, that `npm run build` produces `dist/index.html`:

```bash
python3 skills/web-init/test_web_init.py
```
