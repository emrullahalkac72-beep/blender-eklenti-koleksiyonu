# QuickMaterial Pro

> Hızlı malzeme oluşturma, renk atama ve görsel doku kaplama eklentisi.

| | |
|---|---|
| **Sürüm** | 1.2.0 |
| **Minimum Blender** | 4.5 |
| **Kategori** | Material |
| **Arayüz** | 3D Görünüm ▸ `Q` pie menü, `N` ▸ **QuickMaterial** |
| **Paket** | [`quickmaterial_pro.zip`](../../addons/quickmaterial_pro/quickmaterial_pro.zip) |
| **Lisans** | GPL-3.0-or-later |

## Genel bakış

QuickMaterial Pro, malzeme oluşturma ve doku atama işlerini `Q` pie menüsü ve `N` paneli üzerinden
hızlandırır. Renk paleti, hazır presetler, texture kütüphanesi, gerçek ölçekli kaplama ve
klasör/ZIP'ten PBR paketi kurma gibi özelliklerle mimari görselleştirme ve hızlı iterasyona uygundur.

> Blender 4.5 LTS hedeflenmiştir; sonraki 4.x sürümlerinde de çalışması beklenir.

## Özellikler

- **Pie menü (`Q`):** palet, image texture, yeni materyal, presetler, yüzey ayarları, kopyalama,
  hızlı boyama ve araçlar.
- **Renk:** 24 renkli palet, favoriler, sahne renk seçici.
- **Presetler:** ahşap, metal, altın, cam, plastik, beton, kumaş, seramik, kauçuk, sıva, tuğla,
  emissive; kendi presetlerinizi kaydetme.
- **Kanallar:** Base Color, Roughness, Metallic, Normal, Alpha, Displacement, Emission.
- **Texture setleri:** birden çok dosyayı *Auto* kanalıyla seçme; dosya adı sonundan kanal tanıma
  (`_BaseColor`, `_albedo`, `_diffuse`, `_roughness`, `_metalness`, `_normal`, `_nrm`, `_opacity`,
  `_height`, `_disp`, `_emission` ...). AO haritaları atlanır.
- **Sürükle-bırak:** görsel dosyalarını 3D Görünüm'e bırakma.
- **Projeksiyon:** UV veya Box (nesne uzayı, UV gerekmez).
- **Gerçek ölçek:** metre cinsinden döşeme boyutu (ör. 0.25 × 0.065 m tuğla); World uzayında Box
  projeksiyonla ölçekli nesnelerde bile doğru boyut. **Break Repetition** ile tekrar görünümünü kırma.
- **PBR paketleri:** klasör veya ZIP'ten tek materyal oluşturma; AO'yu base color'a çarpma.
- **Kütüphane:** alt klasörler kategori, arama kutusu, küçük resimler.
- **Malzeme yöneticisi:** malzemeye göre seçim, `.001` kopyalarını birleştirme, nesne/koleksiyon adına
  göre otomatik preset atama, texture bellek raporu, CSV envanter.
- **Fırça presetleri:** boyut, güç, sertlik, aralık, karışım, basınç.
- **Araçlar:** kopyala/bağla/değiştir, yüzey değerlerini eşitle, kullanılmayan slotları kaldır,
  kullanılmayan materyalleri temizle, asset olarak işaretle.
- **Türkçe arayüz** desteği.

## Pie menü

| Dilim | İşlev |
|-------|--------|
| `W` | Renk paleti |
| `E` | Image texture |
| `S` | Yeni materyal |
| `N` | Materyal presetleri |
| `NW` | Yüzey ayarları |
| `NE` | Kopyala / aktar |
| `SW` | Hızlı boyama |
| `SE` | Araçlar |

## Kurulum

1. **Edit ▸ Preferences ▸ Add-ons ▸ Install from Disk...**
2. `addons/quickmaterial_pro/quickmaterial_pro.zip` dosyasını seçin
   (ZIP içinde `quickmaterial_pro/__init__.py` bulunmalıdır).
3. **QuickMaterial Pro** eklentisini etkinleştirin.
4. 3D Görünüm'de `Q` ile pie menüyü veya `N` ▸ **QuickMaterial** sekmesini açın.

## Hızlı kullanım

1. Nesne veya yüz seçin (Object Mode nesneleri, Edit Mode seçili yüzleri işler).
2. `Q` ile pie menüyü açın.
3. `W` paletinden renk, `S` ile yeni materyal, `N` ile preset uygulayın.
4. `E` ile görsel atayın; kanal ve projeksiyonu seçin.
5. `NW` ile yüzey değerlerini ayarlayın; `SE` araçlarıyla temizlik ve yönetim yapın.

## İpuçları

- Smart UV Project ve Cube Projection, UV üretirken nesnenin tüm geometrisini seçer.
- Texture ölçeğinde büyük değer daha çok tekrar demektir; Box modunda 1.0 = Blender birimi başına bir tekrar.
- Gerçek ölçekli döşemelerde Box projeksiyonu ve World uzayını kullanın.
- Değişiklikleri her zaman projenin bir kopyasında test edin.

## Dosya

- [`addons/quickmaterial_pro/quickmaterial_pro.zip`](../../addons/quickmaterial_pro/quickmaterial_pro.zip)
