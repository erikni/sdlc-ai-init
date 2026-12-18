# WEB-INIT – lešení webového projektu

**Verze:** 1.0.0 · **Typ:** skill spouštěný krokem nasazení v onboardingu a na pokyn

Generuje minimální, buildovatelný a nasaditelný základ statického webu pro projekt nastavený přes SDLC.AI. Rozšiřuje onboarding (viz [ONBOARDING.cs.md](ONBOARDING.cs.md)) a řídí se závaznými pravidly v kořenovém [AGENTS.md](../AGENTS.cs.md) (nic se nedomýšlí, souhlas před změnou, secrets nikdy v konfiguraci). Je určen pro **šablony init repozitáře**, takže stejný základ dostane každý webový projekt, ne jen jeden výsledný.

## Kdy se spouští

Když je projekt nastavený přes SDLC.AI **web**, který se má buildovat a nasazovat: při kroku nasazení v onboardingu u nového webu, nebo na pokyn „web init“ / „vygeneruj web“. Nespouští se u newebového projektu a nikdy nepřepisuje soubory existujícího projektu bez vyžádání.

## Co generuje

Generátor [web-init/web_init.py](web-init/web_init.py) zapíše ze šablon v [../templates/web-init](../templates/web-init) do kořene projektu:

| Soubor | Účel |
|---|---|
| `package.json` | `npm run build` vytvoří statický web v `dist/` (bez závislostí, žádný no-op build) |
| `scripts/build.mjs` | zkopíruje `public/` → `dist/` jen pomocí standardní knihovny Node |
| `public/index.html` | dočasná landing page: hlavní doména projektu v `<h1>`, text a badge SDLC AI, jazyk projektu, základní metadata, responzivní a přístupná |
| `.gitignore` | přidá `dist/` a `node_modules/`, zachová existující pravidla |
| `wrangler.json` | **jen** při zvoleném Cloudflare: Workers Static Assets s odděleným preview prostředím, nebo Pages |

Nic se nedomýšlí. Hlavní doména pochází ze vstupů onboardingu (`SITE_URL`); není-li známa, zjisti ji — nevymýšlej. Badge, doména i text se při zápisu do HTML escapují.

## Použití

```bash
python3 skills/web-init/web_init.py --root <projekt> --domain <hlavní-doména> \
    [--lang cs|en] [--deploy cloudflare|docker|none] [--cf-type workers|pages] \
    [--name <jméno worker/projektu>] [--force]
```

- `--domain` je povinná a nikdy se nehádá.
- `--deploy cloudflare` navíc zapíše `wrangler.json`; `--cf-type workers` (výchozí) nebo `pages`.
- `--lang` nastaví `<html lang>` a text landing page (`cs`/`en`).

## Nový web vs. existující projekt

Generátor je **nedestruktivní a idempotentní**: ponechá existující `package.json`, `public/index.html` i `wrangler.json`, řádky do `.gitignore` přidá jen pokud chybí, a opakované spuštění nic nezmění. Tím odděluje **nový web** (soubory vzniknou) od **onboardingu existujícího projektu** (soubory zůstanou). `--force` použij jen k vědomému přepsání.

## Build, preview a deploy

1. **Build:** `npm run build` → statický web v `dist/` (`dist/index.html`).
2. **Lokální preview:** naservíruj `dist/`, např. `python3 -m http.server -d dist 8000`.
3. **Cloudflare preview (nikdy na produkční doméně):**
   - Workers: `npx wrangler deploy --env preview` → adresa `*.workers.dev` (preview prostředí nemá produkční route).
   - Pages: `npx wrangler pages deploy dist` → preview adresa `*.pages.dev`.
4. **Cloudflare produkce:**
   - Workers: `npx wrangler deploy` → vlastní doména v `routes`.
   - Pages: `npx wrangler pages deploy dist` (produkční větev).

V SDLC.AI tento deploy provádějí sdílená workflow, ne ruka: callery `.github/workflows/preview.yml` a `production.yml` projektu předají odpovídající `wrangler_command` (`deploy --env preview` / `deploy` pro Workers, `pages deploy dist` pro Pages) reusable workflow v tomto repozitáři. Po mergi, který nasazuje, počkej na běh (nejvýš 5 minut) a ověř preview / `SITE_URL`.

Secrets (`CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`) jsou v secrets repozitáře, nikdy v `wrangler.json`.

## Testy

[web-init/test_web_init.py](web-init/test_web_init.py) ověří generování (obsah landing page, varianty badge, escapování HTML, `.gitignore`, izolaci preview ve wrangleru, nedestruktivní a idempotentní chování) a — je-li k dispozici Node.js — že `npm run build` vytvoří `dist/index.html`:

```bash
python3 skills/web-init/test_web_init.py
```
