#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Blender eklentilerini doğrular ve yayın paketleri üretir.

Kullanım:
    python tools/package_addons.py           # dist/ altında paketleri üretir
    python tools/package_addons.py --check   # yalnızca doğrular, dosya yazmaz

Üretilenler:
    dist/<eklenti>-<sürüm>.py     (tek dosyalık eklentiler)
    dist/<eklenti>-<sürüm>.zip    (ZIP eklentileri)
    dist/SHA256SUMS.txt           (paket özetleri)
"""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"

ADDONS = [
    {"slug": "cad_precision", "kind": "file", "path": "addons/cad_precision/CAD_FULL.py"},
    {"slug": "mimar_atolyesi", "kind": "file", "path": "addons/mimar_atolyesi/mimar_atolyesi.py"},
    {"slug": "tesisat_pro", "kind": "file", "path": "addons/tesisat_pro/tesisat_pro.py"},
    {"slug": "pbr_master", "kind": "file", "path": "addons/pbr_master/pbr_master_addon_v1_3.py"},
    {"slug": "hizala_pro", "kind": "zip", "path": "addons/hizala_pro/hizala_pro-1.2.1.zip"},
    {"slug": "mekanik_parca_olusturucu", "kind": "zip", "path": "addons/mekanik_parca_olusturucu/mekanik_parca_olusturucu.zip"},
    {"slug": "pbr_asset_studio", "kind": "zip", "path": "addons/pbr_asset_studio/pbr_asset_studio.zip"},
    {"slug": "quickmaterial_pro", "kind": "zip", "path": "addons/quickmaterial_pro/quickmaterial_pro.zip"},
]

VERSION_RE = re.compile(r'"version"\s*:\s*\(([^)]+)\)')
MANIFEST_VERSION_RE = re.compile(r'^\s*version\s*=\s*"([^"]+)"', re.MULTILINE)
MANIFEST_REQUIRED = ("schema_version", "id", "version", "name", "maintainer", "license", "blender_version_min")


def parse_version(text: str) -> str | None:
    match = VERSION_RE.search(text)
    if match:
        parts = [part.strip() for part in match.group(1).split(",")]
        if all(part.isdigit() for part in parts):
            return ".".join(parts)
    match = MANIFEST_VERSION_RE.search(text)
    if match:
        return match.group(1)
    return None


def find_init_name(names: list[str]) -> str | None:
    candidates = [name for name in names if name.endswith("__init__.py")]
    if not candidates:
        return None
    return sorted(candidates, key=lambda name: name.count("/"))[0]


def check_zip(path: Path) -> tuple[list[str], str | None]:
    errors: list[str] = []
    version = None
    try:
        with zipfile.ZipFile(path) as archive:
            bad = archive.testzip()
            if bad:
                errors.append(f"{path.name}: bozuk ZIP girdisi: {bad}")
            names = archive.namelist()
            init_name = find_init_name(names)
            if init_name is None:
                errors.append(f"{path.name}: __init__.py bulunamadı")
                return errors, version

            init_text = archive.read(init_name).decode("utf-8", errors="replace")
            version = parse_version(init_text)

            manifest_name = next((n for n in names if n.endswith("blender_manifest.toml")), None)
            if manifest_name:
                manifest = archive.read(manifest_name).decode("utf-8", errors="replace")
                for key in MANIFEST_REQUIRED:
                    if not re.search(rf"^\s*{re.escape(key)}\s*=", manifest, re.MULTILINE):
                        errors.append(f"{path.name}: manifest alanı eksik: {key}")
                manifest_version = parse_version(manifest)
                if manifest_version:
                    version = manifest_version

            if version is None:
                errors.append(f"{path.name}: sürüm bilgisi okunamadı")

            if "/" in init_name:
                folder = init_name.split("/", 1)[0]
                expected = path.stem
                # Orijinal dosya adı sürüm içerebilir; klasör adı eklenti kimliğiyle eşleşmeli.
                if folder not in {expected, expected.rsplit("-", 1)[0]}:
                    print(f"  not: {path.name} iç klasörü '{folder}'")
    except zipfile.BadZipFile:
        errors.append(f"{path.name}: geçersiz ZIP dosyası")
    return errors, version


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Blender eklenti paketlerini doğrula ve üret.")
    parser.add_argument("--check", action="store_true", help="Yalnızca doğrula, dist/ oluşturma.")
    args = parser.parse_args()

    errors: list[str] = []
    results: list[tuple[str, str, Path]] = []

    print("Eklentiler doğrulanıyor...\n")
    for addon in ADDONS:
        source = ROOT / addon["path"]
        if not source.exists():
            errors.append(f"{addon['slug']}: kaynak bulunamadı: {addon['path']}")
            continue

        if addon["kind"] == "file":
            text = source.read_text(encoding="utf-8", errors="replace")
            version = parse_version(text)
            if version is None:
                errors.append(f"{addon['slug']}: sürüm bilgisi okunamadı")
                version = "0.0.0"
        else:
            zip_errors, version = check_zip(source)
            errors.extend(zip_errors)
            version = version or "0.0.0"

        target_name = f"{addon['slug']}-{version}{source.suffix}"
        results.append((addon["slug"], version, source))
        print(f"  {addon['slug']:<32} {version:<10} {source.suffix:<4} -> {target_name}")

    if errors:
        print("\nHatalar:")
        for error in errors:
            print(f"  - {error}")
        return 1

    if args.check:
        print(f"\nDoğrulama başarılı: {len(results)} eklenti.")
        return 0

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)

    produced: list[Path] = []
    for slug, version, source in results:
        target = DIST / f"{slug}-{version}{source.suffix}"
        shutil.copy2(source, target)
        produced.append(target)

    checksums = []
    for target in sorted(produced):
        checksums.append(f"{sha256(target)}  {target.name}")

    (DIST / "SHA256SUMS.txt").write_text("\n".join(checksums) + "\n", encoding="utf-8")
    print(f"\n{len(produced)} paket üretildi: {DIST.relative_to(ROOT)}")
    print("Özet dosyası: dist/SHA256SUMS.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
