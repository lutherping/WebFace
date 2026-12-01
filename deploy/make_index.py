#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
根据 Vite 构建产物 static/dist/.vite/manifest.json 生成 static/dist/index.html。

项目的 vite.config.js 以 src/main.js 作为构建入口，不会自动生成 index.html，
因此生产部署（Nginx 静态托管）需要本脚本补一个入口页。

用法（在项目根目录执行）：
    python deploy/make_index.py
"""

import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = BASE_DIR / "static" / "dist"
MANIFEST = DIST_DIR / ".vite" / "manifest.json"
TITLE = "监狱人脸识别智能点名系统"


def main() -> int:
    if not MANIFEST.exists():
        print(f"[ERROR] 未找到构建清单: {MANIFEST}")
        print("        请先执行: cd frontend && npm run build")
        return 1

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    entry = None
    for key, item in manifest.items():
        if item.get("isEntry"):
            entry = item
            break

    if not entry:
        print("[ERROR] manifest.json 中没有 isEntry 条目")
        return 1

    js_file = "/" + entry["file"]
    css_files = ["/" + css for css in entry.get("css", [])]

    preload = []
    for imported in entry.get("imports", []):
        chunk = manifest.get(imported)
        if chunk and chunk.get("file", "").endswith(".js"):
            preload.append("/" + chunk["file"])

    lines = [
        "<!DOCTYPE html>",
        '<html lang="zh-CN">',
        "  <head>",
        '    <meta charset="UTF-8" />',
        '    <meta name="viewport" content="width=device-width, initial-scale=1.0" />',
        f"    <title>{TITLE}</title>",
    ]
    for href in css_files:
        lines.append(f'    <link rel="stylesheet" href="{href}" />')
    for href in dict.fromkeys(preload):
        lines.append(f'    <link rel="modulepreload" href="{href}" />')
    lines += [
        "  </head>",
        "  <body>",
        '    <div id="app"></div>',
        f'    <script type="module" src="{js_file}"></script>',
        "  </body>",
        "</html>",
        "",
    ]

    out = DIST_DIR / "index.html"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] 已生成 {out}")
    print(f"     入口 JS : {js_file}")
    print(f"     入口 CSS: {', '.join(css_files) if css_files else '(无)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
