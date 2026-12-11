# Uyumluluk

Bu sayfa, eklentilerin Blender sürümleriyle uyumluluğunu ve birlikte kullanım notlarını özetler.

## Sürüm matrisi

| Eklenti | Sürüm | Minimum Blender | Önerilen | Paket türü | Durum |
|---------|-------|-----------------|----------|------------|-------|
| CAD Precision | 1.5.0 | 4.0 | 4.2+ | `.py` | Kararlı |
| Mimar Atölyesi | 1.0.0 | 3.6 | 4.0+ | `.py` | Kararlı |
| Tesisat Pro | 1.0.0 | 3.6 | 4.0+ | `.py` | Kararlı |
| PBR Master | 1.3.0 | 3.0 | 3.6+ | `.py` | Kararlı |
| Hizala Pro | 1.2.1 | 4.2 | 4.5+ | Extension `.zip` | Kararlı |
| Mekanik Parça Oluşturucu | 1.1.0 | 4.2 | 4.5+ | Klasör `.zip` | Kararlı |
| PBR Asset Studio | 1.0.0 | 4.0 | 4.2+ | Klasör `.zip` | Kararlı |
| QuickMaterial Pro | 1.2.0 | 4.5 | 4.5 LTS | Klasör `.zip` | Kararlı |

> Eklentilerin `bl_info` ve `blender_manifest.toml` alanlarındaki kendi sürüm bilgileri esastır.
> Bu tablo, depodaki paketlerin mevcut sürümlerini yansıtır.

## Blender sürümleri

- **Blender 3.6 LTS:** Mimar Atölyesi, Tesisat Pro ve PBR Master çalışır. 4.2+ gerektiren eklentiler kurulamaz.
- **Blender 4.0 – 4.1:** CAD Precision, Mimar Atölyesi, Tesisat Pro, PBR Master, PBR Asset Studio çalışır.
- **Blender 4.2 – 4.4:** Tüm eklentiler çalışır; Hizala Pro Extension olarak kurulur.
- **Blender 4.5 LTS:** Tüm eklentiler için önerilen sürüm.

## Birlikte kullanım

Eklentiler farklı panel ve kayıt alanları kullandığı için genellikle çakışmadan birlikte çalışır.
Dikkat edilmesi gereken tek konu malzeme eklentileridir:

| Eklenti grubu | Not |
|---------------|-----|
| CAD Precision + Mekanik Parça | Birlikte kullanılabilir; CAD genel modelleme, Mekanik özel parça üretir. |
| Mimar Atölyesi + Hizala Pro | Birlikte kullanılabilir; Hizala Pro yerleşimi hassaslaştırır. |
| Tesisat Pro + Mimar Atölyesi | Birlikte kullanılabilir; tesisat elemanları mimari sahneye yerleştirilebilir. |
| PBR Master + PBR Asset Studio | Birlikte kullanılabilir; PBR Master doku/bake, Asset Studio kütüphane yönetimi yapar. |
| PBR Master + QuickMaterial Pro | İkisi de malzeme paneli ekler; panel kalabalığını azaltmak için yalnızca birini etkin bırakın. |
| PBR Asset Studio + QuickMaterial Pro | Birlikte kullanılabilir; ikisi de kütüphane tarar, farklı klasörler kullanın. |

## İşletim sistemi

Eklentiler Blender'ın Python API'sini kullanır ve platformdan bağımsızdır:

- Windows 10/11
- macOS (Intel / Apple Silicon)
- Linux

Dosya yolları ve web indirme özellikleri işletim sistemine göre farklı davranabilir; sorun durumunda
issue açın.

## GPU / render motoru notları

- **Cycles:** PBR Master bake ve displacement, PBR Asset Studio displacement özellikleri Cycles'ta tam çalışır.
- **EEVEE:** Malzeme önizlemeleri ve doku kaplama çalışır; bake ve gerçek displacement yerine
  ilgili motor ayarları gerekir.
- **GPU:** Web'den PBR indirme ve texture işleme CPU tabanlıdır; harici GPU gerekmez.

## Dil desteği

| Eklenti | Arayüz dili |
|---------|-------------|
| CAD Precision | Türkçe |
| Mimar Atölyesi | Türkçe |
| Tesisat Pro | Türkçe |
| PBR Master | Türkçe / İngilizce karışık |
| Hizala Pro | Türkçe |
| Mekanik Parça Oluşturucu | Türkçe |
| PBR Asset Studio | Türkçe |
| QuickMaterial Pro | Türkçe / İngilizce (çeviri destekli) |
