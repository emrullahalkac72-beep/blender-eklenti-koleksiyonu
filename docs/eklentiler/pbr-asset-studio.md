# PBR Asset Studio

> Texture, PBR materyal, HDRI ve `.blend` asset yönetimi.

| | |
|---|---|
| **Sürüm** | 1.0.0 |
| **Minimum Blender** | 4.0 |
| **Kategori** | Material |
| **Arayüz** | 3D Görünüm ▸ `N` ▸ **PBR Studio** |
| **Paket** | [`pbr_asset_studio.zip`](../../addons/pbr_asset_studio/pbr_asset_studio.zip) |
| **Lisans** | GPL-3.0-or-later |

## Genel bakış

PBR Asset Studio, bir kütüphane klasörünü tarayarak texture setlerini tanır, PBR materyallerini
kurar, HDRI dosyalarını dünyaya bağlar ve `.blend` asset'lerini sahneye aktarır. Ayrıca sahne
verisindeki kullanılmayan (orphan) verileri temizleyerek dosya boyutunu ve düzeni korur.

## Özellikler

- **Kütüphane tarama:** klasörleri tarama, alt klasörleri kategori olarak listeleme, "Kütüphaneyi Yenile".
- **Harita tanıma:** Poly Haven (`_diff`, `_nor_gl`, `_arm`), ambientCG (`_Color`, `_NormalGL`, `_Roughness`)
  ve Quixel benzeri adlandırmaları otomatik tanıma.
- **PBR materyal kurulumu:** Base Color, Roughness, Metallic, Normal, Height, AO haritalarından
  Principled BSDF ağacı oluşturma.
- **Normal DX desteği:** NormalDX haritalarında yeşil kanalı otomatik ters çevirme.
- **AO entegrasyonu:** AO haritasını base color'a çarpma.
- **HDRI dünyası:** `.exr`/`.hdr` dosyalarını World'e bağlama; güç, Z döndürme, arka plan görünürlüğü.
- **Asset yönetimi:** `.blend` içeriğini okuma, Link/Append, orphan (0 users) tarama ve temizlik.
- **UV ve mapping:** Smart UV Project ve Mapping düğümleri.
- **Displacement:** Cycles için displacement kurulumu.
- **Küçük resimler:** kütüphane öğeleri için önizleme.

## Önerilen kütüphane düzeni

```text
Kutuphane/
├── Materials/
│   └── Wood_Floor_01/
│       ├── wood_floor_diff_2k.jpg
│       ├── wood_floor_nor_gl_2k.png
│       └── wood_floor_rough_2k.jpg
├── HDRI/
│   ├── studio_small_08_4k.exr
│   └── sunset_2k.hdr
└── Assets/
    ├── mobilya.blend
    └── bitkiler.blend
```

- Bir klasörde birden çok materyal seti varsa dosya önekine göre ayrı listelenir.
- Harita adı taşımayan `.exr` dosyaları HDRI olarak değerlendirilir.
- Alt klasörler kütüphane kategorisi olarak kullanılır.

## Kurulum

1. **Edit ▸ Preferences ▸ Add-ons ▸ Install from Disk...**
2. `addons/pbr_asset_studio/pbr_asset_studio.zip` dosyasını seçin
   (ZIP içinde `pbr_asset_studio/__init__.py` bulunmalıdır).
3. **PBR Asset Studio** eklentisini etkinleştirin.
4. Tercihlerden **Kütüphane Klasörü**'nü seçin.
5. 3D Görünüm'de `N` ▸ **PBR Studio** ▸ **Kütüphaneyi Yenile**.

## Hızlı kullanım

1. Tercihlerden kütüphane klasörünü ve alt klasör adlarını ayarlayın.
2. **Kütüphaneyi Yenile** ile taramayı başlatın.
3. Bir materyal seti seçip **PBR Materyal Oluştur** ile materyali kurun.
4. HDRI listesinden bir dosya seçip dünyaya bağlayın.
5. Assets listesinden `.blend` öğelerini Link/Append ile sahneye alın.
6. **Temizlik** araçlarıyla orphan verileri temizleyin.

## İpuçları

- Tarama sonuçları dosyaya kaydedilmez; açılışta otomatik yeniden taranır (tercihlerden kapatılabilir).
- HDRI arka planını gizlerken ışığın gelmeye devam etmesi için Cycles'ta World ▸ Ray Visibility ▸ Camera
  kapatılabilir; EEVEE için Light Path "Is Camera Ray" ile düz renge geçilebilir.
- Displacement'ın gerçek yer değiştirme yapması için yeterli Subdivision gerekir.
- Silme işlemlerinden önce orphan temizliğinin neleri kaldıracağını kontrol edin.

## Dosya

- [`addons/pbr_asset_studio/pbr_asset_studio.zip`](../../addons/pbr_asset_studio/pbr_asset_studio.zip)
