#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Depodaki Markdown dosyalarında bozuk göreli bağlantıları bulur.

Kullanım:
    python tools/check_links.py

Harici (http/https), e-posta ve sayfa içi (#...) bağlantılar atlanır.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "dist", "__pycache__", ".venv", "venv", "node_modules"}
MARKDOWN_LINK = re.compile(r"\]\(([^)]+)\)")
HTML_SRC = re.compile(r'\bsrc="([^"]+)"')


def markdown_files() -> list[Path]:
    files = []
    for path in ROOT.rglob("*.md"):
        parts = path.relative_to(ROOT).parts
        if any(part in SKIP_DIRS for part in parts):
            continue
        files.append(path)
    return sorted(files)


def mask_fenced_code(text: str) -> str:
    """Kod bloklarını boşlukla maskeleyerek satır numaralarını korur."""
    masked: list[str] = []
    in_fence = False
    for line in text.splitlines(keepends=True):
        if re.match(r"^\s*(```|~~~)", line):
            in_fence = not in_fence
            masked.append(re.sub(r"[^\n]", " ", line))
        elif in_fence:
            masked.append(re.sub(r"[^\n]", " ", line))
        else:
            masked.append(line)
    return "".join(masked)


def check_file(path: Path) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    searchable = mask_fenced_code(text)
    candidates = [(m.group(1), m.start()) for m in MARKDOWN_LINK.finditer(searchable)]
    candidates += [(m.group(1), m.start()) for m in HTML_SRC.finditer(searchable)]

    for raw, position in candidates:
        link = raw.strip()
        if not link or link.startswith(("http://", "https://", "mailto:", "#", "data:")):
            continue
        link = link.split("#", 1)[0].split("?", 1)[0]
        if not link:
            continue
        target = (path.parent / unquote(link)).resolve()
        if not target.exists():
            line = text.count("\n", 0, position) + 1
            errors.append(f"{path.relative_to(ROOT)}:{line}: {raw}")
    return errors


def main() -> int:
    files = markdown_files()
    errors: list[str] = []
    for path in files:
        errors.extend(check_file(path))

    if errors:
        print("Bozuk bağlantılar:")
        for error in errors:
            print(f"  - {error}")
        return 1

    print(f"Bağlantı kontrolü başarılı: {len(files)} Markdown dosyası tarandı.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
