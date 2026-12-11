# Eklentiler

Bu klasördeki her alt klasör bir Blender eklentisini içerir. Kurulum için ilgili dosyayı
**Edit ▸ Preferences ▸ Add-ons ▸ Install from Disk...** ile seçin.

| Eklenti | Sürüm | Blender | Kurulum dosyası | Doküman |
|---------|-------|---------|-----------------|---------|
| CAD Precision | 1.5.0 | 4.0+ | [`cad_precision/CAD_FULL.py`](./cad_precision/CAD_FULL.py) | [cad-precision.md](../docs/eklentiler/cad-precision.md) |
| Mimar Atölyesi | 1.0.0 | 3.6+ | [`mimar_atolyesi/mimar_atolyesi.py`](./mimar_atolyesi/mimar_atolyesi.py) | [mimar-atolyesi.md](../docs/eklentiler/mimar-atolyesi.md) |
| Tesisat Pro | 1.0.0 | 3.6+ | [`tesisat_pro/tesisat_pro.py`](./tesisat_pro/tesisat_pro.py) | [tesisat-pro.md](../docs/eklentiler/tesisat-pro.md) |
| PBR Master | 1.3.0 | 3.0+ | [`pbr_master/pbr_master_addon_v1_3.py`](./pbr_master/pbr_master_addon_v1_3.py) | [pbr-master.md](../docs/eklentiler/pbr-master.md) |
| Hizala Pro | 1.2.1 | 4.2+ | [`hizala_pro/hizala_pro-1.2.1.zip`](./hizala_pro/hizala_pro-1.2.1.zip) | [hizala-pro.md](../docs/eklentiler/hizala-pro.md) |
| Mekanik Parça Oluşturucu | 1.1.0 | 4.2+ | [`mekanik_parca_olusturucu/mekanik_parca_olusturucu.zip`](./mekanik_parca_olusturucu/mekanik_parca_olusturucu.zip) | [mekanik-parca-olusturucu.md](../docs/eklentiler/mekanik-parca-olusturucu.md) |
| PBR Asset Studio | 1.0.0 | 4.0+ | [`pbr_asset_studio/pbr_asset_studio.zip`](./pbr_asset_studio/pbr_asset_studio.zip) | [pbr-asset-studio.md](../docs/eklentiler/pbr-asset-studio.md) |
| QuickMaterial Pro | 1.2.0 | 4.5+ | [`quickmaterial_pro/quickmaterial_pro.zip`](./quickmaterial_pro/quickmaterial_pro.zip) | [quickmaterial-pro.md](../docs/eklentiler/quickmaterial-pro.md) |

## Paket türleri

- **`.py`:** Tek dosyalık klasik Blender eklentisi. Doğrudan kurulabilir.
- **`.zip` (klasör):** İçinde eklenti klasörü ve `__init__.py` bulunan klasik eklenti.
- **`.zip` (Extension):** `blender_manifest.toml` içeren Blender 4.2+ Extension paketi.

## Yeni sürüm paketleme

Depo kökünde:

```bash
python tools/package_addons.py
```

komutu `dist/` klasöründe kuruluma hazır dosyaları ve `SHA256SUMS.txt` özetini üretir.
Paketleri doğrulamak için:

```bash
python tools/package_addons.py --check
```
