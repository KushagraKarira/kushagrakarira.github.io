# kushagrakarira.com

Static personal site, writing archive, and browser tools hosted on GitHub Pages (with offline desktop builds via Tauri v2).

## Local Preview

```bash
python3 -m http.server 8000
```

Then open `http://localhost:8000`. Note that GitHub Pages serves clean extensionless URLs (e.g. `/about` -> `about.html`, `/Phinance/moni` -> `Phinance/moni.html`).

## Structure & Conventions

- **`style.css`** — Shared Libadwaita-inspired stylesheet with OLED dark mode, OS accent-color support, grouped row buttons (`.top`/`.bottom`/`.single`), and `.hbar` tool headers.
- **`header.js`** — Injects fallback SEO/OG/PWA `<head>` tags, registers `/service-worker.js`, and renders the floating bottom navigation pill on pages containing `<nav class="header" data-site-header></nav>`.
- **`service-worker.js`** — Precaches core routes, static assets, and pinned CDN libraries (excluding `Phinance/data.csv.gz`).
- **`/Tools`** — Unified hub grouping Utilities (`MD2PDF`, `PDF Studio`, `ChatLinker`, `Dashboard`) and `Phinance` (`Balance Sheet`, `New Companies`, `Stock Prices`, `Exchange Rates`, `QR-AMT for UPI`).
  - `/home` — Second-monitor dashboard (clock, astronomy, weather/METAR, world clocks, FX calculator, scratchpad).
  - `/MD` — Client-side Markdown editor with vector PDF export.
  - `/PDF` — Local PDF toolkit.
  - `/Phinance/` — Balance sheet lookup, stock prices, Frankfurter FX matrix, compressed Indian companies dataset viewer (`data.csv.gz` inflated client-side via `DecompressionStream`), and UPI QR generator.
  - `/ChatLinker/` — WhatsApp click-to-chat sender without saving contacts.
- **Content**: `/Blog` (stories, thoughts, guides, and poems — `/Poems` redirects to `/Blog#poems`), `/Gallery`, `/about`, `/ragnarok`.

## Automation

- **`static.yml`** — Deploys to GitHub Pages on pushes to `master`.
- **`check.yml`** — Validates JS syntax, inline `<script>` blocks, local links, unified header/CSS/SW/manifest, and `.github/scripts/bundle.py` on pushes/PRs.
- **`sitemap.yml`** — Generates clean-URL `sitemap.xml` (excluding `404.html` and `noindex` pages) when HTML files are added, deleted, or renamed.
- **`AppImage.yml` & `Windows.yml`** — Monthly offline Tauri v2 builds using the shared `.github/scripts/bundle.py` and `.github/scripts/scaffold_tauri.py` scripts (excludes `Phinance/data.csv.gz` and vendors CDN scripts locally). Linux releases include `.zsync` update metadata and `.sha256` checksums for in-place updates via AppImageUpdate / Gear Lever.
