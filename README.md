# kushagrakarira.com

Static personal site, writing archive, and browser tools hosted on GitHub Pages (with offline desktop builds via Tauri v2).

## Local Preview

```bash
python3 -m http.server 8000
```

Then open `http://localhost:8000`. Note that GitHub Pages serves clean extensionless URLs (e.g. `/about` -> `about.html`, `/Tools/moni` -> `Tools/moni.html`).

## Structure & Conventions

- **`style.css`** — Shared Libadwaita-inspired stylesheet with OLED dark mode, OS accent-color support, grouped row buttons (`.top`/`.bottom`/`.single`), and `.hbar` tool headers.
- **`header.js`** — Injects fallback SEO/OG/PWA `<head>` tags, registers `/service-worker.js`, and renders the floating bottom navigation pill on pages containing `<nav class="header" data-site-header></nav>`.
- **`service-worker.js`** — Precaches core routes, static assets, and self-hosted `/vendor/` JS libraries (cache-first for `/vendor/`, excluding `Tools/data.csv.gz`).
- **`/Tools`** — Unified hub for everything in `Tools/`:
  - `/Tools/MD` — Client-side Markdown editor with vector PDF export.
  - `/Tools/PDF` — Local PDF toolkit.
  - `/Tools/ChatLinker` — WhatsApp click-to-chat sender without saving contacts.
  - `/Tools/home` — Second-monitor dashboard (clock, astronomy, weather/METAR via `Tools/icao.csv`, `Tools/metar.json` from aviationweather.gov + Open-Meteo fallback, world clocks, FX calculator via `Tools/fx-rates.json`, inline tasks, scratchpad).
  - `/Tools/balance-sheet`, `/Tools/new` (`data.csv.gz` inflated client-side via `DecompressionStream`), `/Tools/stoks` (Nifty 50 snapshots), `/Tools/moni` (`fx-rates.json`), `/Tools/UPI`.
- **Content**: `/Blog` (all stories, thoughts, guides, and poems live in `Blog/`), `/Gallery`, `/about`.
- **Assets**: All images live under `images/` (`favicon.svg`, `icon.svg`, `icons/*.svg`, `gallery/*.svg`, plus `icon.png` (1024×1024) for `og:image`/PWA/Tauri, `icon-192.png` for PWA, and `apple-touch-icon.png` (180×180) for iOS).

## Automation

- **`static.yml`** — Deploys to GitHub Pages on pushes to `master`.
- **`check.yml`** — Validates JS syntax, inline `<script>` blocks, local links, unified header/CSS/SW/manifest, and `.github/scripts/bundle.py` on pushes/PRs.
- **`india-stocks.yml`**, **`fx-rates.yml`**, **`metar.yml`** — Scheduled snapshot workflows updating `Tools/india-stocks.json`, `Tools/india-balance-sheets.json`, `Tools/fx-rates.json`, and `Tools/metar.json` (bypassing client-side API calls and `aviationweather.gov` CORS).
- **`sitemap.yml`** — Generates clean-URL `sitemap.xml` (excluding `404.html` and `noindex` pages) when HTML files are added, deleted, or renamed.
- **`AppImage.yml` & `Windows.yml`** — Monthly offline Tauri v2 builds using the shared `.github/scripts/bundle.py` and `.github/scripts/scaffold_tauri.py` scripts (excludes `Tools/data.csv.gz` and vendors CDN scripts locally). Linux releases include `.zsync` update metadata and `.sha256` checksums for in-place updates via AppImageUpdate / Gear Lever.
