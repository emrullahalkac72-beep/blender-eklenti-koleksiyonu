# Değişiklik Günlüğü

Bu dosya depodaki eklenti koleksiyonunun sürüm geçmişini kaydeder.
Biçim [Keep a Changelog](https://keepachangelog.com/tr/1.1.0/) temellidir.

## [1.0.0] - 2026-12-11

### Eklendi

- 8 Blender eklentisi tek depoda toplandı ve kategorilere göre düzenlendi.
- Eklentiler için Türkçe tanıtım README'si hazırlandı.
- Her eklenti için ayrıntılı dokümantasyon sayfaları eklendi:
  - CAD Precision
  - Mimar Atölyesi
  - Tesisat Pro
  - PBR Master
  - Hizala Pro
  - Mekanik Parça Oluşturucu
  - PBR Asset Studio
  - QuickMaterial Pro
- Kurulum kılavuzu, uyumluluk matrisi, katkı rehberi ve issue/PR şablonları eklendi.
- GitHub'a yayınlama rehberi (`docs/github-yayinlama.md`) eklendi.
- Depo kapak görseli (`docs/gorseller/kapak.svg`) ve ekran görüntüsü kılavuzu eklendi.
- `tools/check_links.py` ile Markdown bağlantı kontrolü eklendi.
- `tools/package_addons.py` ile doğrulama, paketleme ve SHA256 özeti üretimi eklendi.
- GitHub Actions doğrulama iş akışı (`.github/workflows/validate.yml`) eklendi.
- `.editorconfig` ve genişletilmiş `.gitignore` eklendi.
- GPL-3.0 lisans metni eklendi.

### Eklenti sürümleri

| Eklenti | Sürüm |
|---------|-------|
| CAD Precision | 1.5.0 |
| Mimar Atölyesi | 1.0.0 |
| Tesisat Pro | 1.0.0 |
| PBR Master | 1.3.0 |
| Hizala Pro | 1.2.1 |
| Mekanik Parça Oluşturucu | 1.1.0 |
| PBR Asset Studio | 1.0.0 |
| QuickMaterial Pro | 1.2.0 |

---

## Şablon

Yeni sürümlerde aşağıdaki başlıkları kullanın:

```markdown
## [X.Y.Z] - YYYY-MM-DD

### Eklendi
- ...

### Değişti
- ...

### Düzeltildi
- ...

### Kaldırıldı
- ...
```
