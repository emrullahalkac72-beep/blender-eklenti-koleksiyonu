# Ekran Görüntüleri

Bu klasör, README ve eklenti dokümanlarında kullanılacak görseller için ayrılmıştır.
Görseller eklenene kadar depo kapak görseli (`kapak.svg`) ile sunulur.

## Önerilen görseller

| Eklenti | Önerilen dosya adı | İçerik |
|---------|--------------------|--------|
| CAD Precision | `cad-precision-01.png` | N paneli + ölçü HUD'u |
| Mimar Atölyesi | `mimar-atolyesi-01.png` | Kat planı ve oda yerleşimi |
| Tesisat Pro | `tesisat-pro-01.png` | Boru çizimi ve canlı ölçü etiketi |
| PBR Master | `pbr-master-01.png` | PBR set atama paneli |
| Hizala Pro | `hizala-pro-01.png` | Akıllı Taşı kılavuz çizgileri |
| Mekanik Parça Oluşturucu | `mekanik-parca-01.png` | Dişli ve cıvata örnekleri |
| PBR Asset Studio | `pbr-asset-studio-01.png` | Kütüphane tarama sonuçları |
| QuickMaterial Pro | `quickmaterial-pro-01.png` | `Q` pie menüsü |

## Kurallar

- **Çözünürlük:** en az 1600 × 900 piksel, tercihen 1920 × 1080.
- **Biçim:** PNG (ekran görüntüsü) veya WebP; şeffaflık gerekiyorsa PNG.
- **Dosya boyutu:** görsel başına 1 MB altında tutmaya çalışın.
- **İçerik:** yalnızca eklentinin kendi arayüzünü ve sonucunu gösterin; kişisel veri, e-posta,
  dosya yolu veya üçüncü taraf telifli içerik bulunmasın.
- **Adlandırma:** küçük harf, tire ve iki haneli sıra numarası: `cad-precision-01.png`.

## README'ye ekleme

Görsel eklendikten sonra ilgili doküman sayfasına şu biçimde bağlayın:

```markdown
![CAD Precision N paneli](../gorseller/cad-precision-01.png)
```

Ana README'de kapak görseli şu şekilde kullanılır:

```html
<img src="./docs/gorseller/kapak.svg" alt="Blender Eklenti Koleksiyonu" width="100%">
```

> Not: Ekran görüntüleri Blender 4.5 LTS üzerinde, varsayılan tema ile alınmalıdır.
