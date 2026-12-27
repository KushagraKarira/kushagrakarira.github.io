#!/usr/bin/env python3
"""Scaffold minimal Tauri v2 wrapper for AppImage or Windows builds."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path

CARGO_TOML = """\
[package]
name = "kushagra-karira"
version = "1.0.0"
edition = "2021"

[build-dependencies]
tauri-build = { version = "2", features = [] }

[dependencies]
tauri = { version = "2", features = [] }

[profile.release]
opt-level = "s"
lto = true
codegen-units = 1
panic = "abort"
strip = true
"""

BUILD_RS = """\
fn main() {
    tauri_build::build();
}
"""

MAIN_RS = """\
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
    tauri::Builder::default()
        .run(tauri::generate_context!())
        .expect("error while running application");
}
"""

CAPABILITIES = {
    "$schema": "../gen/schemas/desktop-schema.json",
    "identifier": "default",
    "description": "Default window permissions",
    "windows": ["main"],
    "permissions": ["core:default"],
}


def find_icon_src() -> Path | None:
    for name in ("images/icon.png", "images/apple-touch-icon.png"):
        p = Path(name)
        if p.exists():
            return p
    return None


def make_icons(icons_dir: Path, target: str) -> list[str]:
    src = find_icon_src()
    png_out = icons_dir / "icon.png"
    magick_bin = shutil.which("magick") or shutil.which("convert")
    if not magick_bin:
        raise SystemExit("ImageMagick (magick/convert) not found on PATH")

    if target == "windows":
        ico_out = icons_dir / "icon.ico"
        if src:
            subprocess.run([magick_bin, str(src), "-resize", "256x256", "-define", "png:color-type=6", str(png_out)], check=True)
            subprocess.run([magick_bin, str(src), "-define", "icon:auto-resize=256,128,64,48,32,16", str(ico_out)], check=True)
        else:
            subprocess.run([magick_bin, "-size", "256x256", "xc:#3584e4", "-define", "png:color-type=6", str(png_out)], check=True)
            subprocess.run([magick_bin, "-size", "256x256", "xc:#3584e4", "-define", "icon:auto-resize=256,128,64,48,32,16", str(ico_out)], check=True)
        return ["icons/icon.ico", "icons/icon.png"]

    if src:
        subprocess.run([magick_bin, str(src), "-resize", "512x512", "-define", "png:color-type=6", str(png_out)], check=True)
    else:
        subprocess.run([magick_bin, "-size", "512x512", "xc:#3584e4", "-define", "png:color-type=6", str(png_out)], check=True)
    return ["icons/icon.png"]


def scaffold(target: str, root: Path = Path("src-tauri"), generate_icons: bool = True) -> None:
    src_dir = root / "src"
    icons_dir = root / "icons"
    cap_dir = root / "capabilities"
    for d in (src_dir, icons_dir, cap_dir):
        d.mkdir(parents=True, exist_ok=True)

    if generate_icons:
        icons = make_icons(icons_dir, target)
    else:
        icons = ["icons/icon.ico", "icons/icon.png"] if target == "windows" else ["icons/icon.png"]

    (root / "Cargo.toml").write_text(CARGO_TOML, encoding="utf-8")
    (root / "build.rs").write_text(BUILD_RS, encoding="utf-8")
    (src_dir / "main.rs").write_text(MAIN_RS, encoding="utf-8")
    (cap_dir / "default.json").write_text(json.dumps(CAPABILITIES, indent=2) + "\n", encoding="utf-8")

    tauri_conf = {
        "$schema": "https://schema.tauri.app/config/2",
        "productName": "Kushagra Karira",
        "version": "1.0.0",
        "identifier": "com.kushagrakarira.app",
        "build": {"frontendDist": "../dist"},
        "app": {
            "windows": [
                {
                    "title": "Kushagra Karira",
                    "width": 1120,
                    "height": 780,
                    "resizable": True,
                }
            ],
            "security": {"csp": None},
        },
        "bundle": {
            "active": True,
            "targets": ["nsis"] if target == "windows" else ["appimage"],
            "icon": icons,
        },
    }
    (root / "tauri.conf.json").write_text(json.dumps(tauri_conf, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=("appimage", "windows"), required=True)
    args = parser.parse_args()
    scaffold(args.target)
    print(f"Scaffolded Tauri v2 wrapper for {args.target}.")
