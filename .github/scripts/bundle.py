#!/usr/bin/env python3
"""Bundle static site into dist/ and vendor CDN scripts for offline Tauri builds."""

import re
import shutil
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

SKIP_DIRS = {".git", ".github", "dist", "src-tauri", "node_modules"}
SKIP_FILES = {
    ("Tools", "data.csv"),
    ("Tools", "data.csv.gz"),
}

SCRIPT_RE = re.compile(
    r'<script([^>]*?)\ssrc=["\'](https://[^"\']+)["\']([^>]*)></script>',
    re.IGNORECASE,
)
WORKER_RE = re.compile(r'(["\'])(https://[^"\']*pdf\.worker[^"\']*\.js)\1')
GFONT_RE = re.compile(
    r'<link[^>]+href=["\']https://fonts\.(?:googleapis|gstatic)\.com[^"\']*["\'][^>]*>\s*',
    re.IGNORECASE,
)


def bundle(root: Path = Path("."), dist: Path = Path("dist"), dry_run: bool = False) -> list[str]:
    vendor = dist / "vendor"
    if dist.exists():
        shutil.rmtree(dist)
    vendor.mkdir(parents=True)

    root_resolved = root.resolve()

    def _ignore(dirpath: str, names: list[str]) -> set[str]:
        rel = Path(dirpath).resolve().relative_to(root_resolved)
        return {n for n in names if (rel.as_posix(), n) in SKIP_FILES}

    for item in root.iterdir():
        if item.name in SKIP_DIRS or item.name.startswith("."):
            continue
        dest = dist / item.name
        if item.is_dir():
            shutil.copytree(item, dest, ignore=_ignore, dirs_exist_ok=True)
        else:
            shutil.copy2(item, dest)

    downloaded: dict[str, str] = {}

    def fetch_vendor(url: str) -> str:
        if url in downloaded:
            return downloaded[url]
        name = Path(urlparse(url).path).name or f"lib-{len(downloaded)}.js"
        target = vendor / name
        if not dry_run and not target.exists():
            print(f"Vendoring {url} -> /vendor/{name}")
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                target.write_bytes(resp.read())
        local_path = f"/vendor/{name}"
        downloaded[url] = local_path
        return local_path

    for html_path in sorted(dist.rglob("*.html")):
        rel_dir = html_path.parent.relative_to(dist)
        if rel_dir.parts and rel_dir.parts[0] == "vendor":
            continue
        prefix = "/" if str(rel_dir) == "." else f"/{rel_dir.as_posix()}/"
        text = html_path.read_text(encoding="utf-8", errors="ignore")
        text = GFONT_RE.sub("", text)

        def repl_script(m: re.Match[str]) -> str:
            attrs = re.sub(r'\s+(?:integrity|crossorigin)=["\'][^"\']*["\']', "", m.group(1) + m.group(3))
            local = fetch_vendor(m.group(2))
            return f'<script{attrs} src="{local}"></script>'

        text = SCRIPT_RE.sub(repl_script, text)
        text = WORKER_RE.sub(lambda m: f"{m.group(1)}{fetch_vendor(m.group(2))}{m.group(1)}", text)
        text = text.replace("https://kushagrakarira.com/", "/")
        text = re.sub(r'(href|src)=["\']\.\./', r'\1="/', text)
        text = re.sub(r'(href|src)=["\']\./', rf'\1="{prefix}', text)

        html_path.write_text(text, encoding="utf-8")

        if html_path.name.lower() not in ("index.html", "404.html"):
            clean_dir = html_path.parent / html_path.stem
            clean_dir.mkdir(exist_ok=True)
            (clean_dir / "index.html").write_text(text, encoding="utf-8")

    return list(downloaded.keys())


if __name__ == "__main__":
    urls = bundle()
    print(f"Bundled site with {len(urls)} vendored script(s).")
