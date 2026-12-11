# Blender Eklenti Koleksiyonu

<p align="center">
  <img src="./docs/gorseller/kapak.svg" alt="Blender Eklenti Koleksiyonu" width="100%">
</p>

**Mimarlık, mekanik, tesisat, CAD ve malzeme üretimi için 8 güçlü Blender eklentisi.**

[![Blender](https://img.shields.io/badge/Blender-3.6%2B%20%E2%80%93%204.5-orange?logo=blender&logoColor=white)](https://www.blender.org/)
[![Eklenti](https://img.shields.io/badge/eklenti-8-blue)](./addons)
[![Lisans](https://img.shields.io/badge/lisans-GPL--3.0--or--later-green)](./LICENSE)
[![Dil](https://img.shields.io/badge/aray%C3%BCz-T%C3%BCrk%C3%A7e-red)](./README.md)
[![Sürüm](https://img.shields.io/github/v/release/emrullahalkac72-beep/blender-eklenti-koleksiyonu?label=s%C3%BCr%C3%BCm&color=blue)](https://github.com/emrullahalkac72-beep/blender-eklenti-koleksiyonu/releases)
[![Validate](https://github.com/emrullahalkac72-beep/blender-eklenti-koleksiyonu/actions/workflows/validate.yml/badge.svg)](https://github.com/emrullahalkac72-beep/blender-eklenti-koleksiyonu/actions/workflows/validate.yml)

Bu depo, günlük Blender iş akışında kullanılan eklentilerin tek bir yerde toplandığı bir koleksiyondur.
Eklentiler birbirinden bağımsızdır; ihtiyacınız olanı tek tek kurabilir veya hepsini birlikte kullanabilirsiniz.

---

## İçindekiler

- [Eklentilere genel bakış](#eklentilere-genel-bakış)
- [Hızlı kurulum](#hızlı-kurulum)
- [Eklenti detayları](#eklenti-detayları)
- [Uyumluluk matrisi](#uyumluluk-matrisi)
- [Depo yapısı](#depo-yapısı)
- [Paketleme ve doğrulama](#paketleme-ve-doğrulama)
- [GitHub'a yayınlama](#githuba-yayınlama)
- [Sık sorulan sorular](#sık-sorulan-sorular)
- [Katkı ve geri bildirim](#katkı-ve-geri-bildirim)
- [Lisans](#lisans)

---

## Eklentilere genel bakış

| # | Eklenti | Kategori | Blender | Paket | Öne çıkan özellik |
|---|---------|----------|---------|-------|-------------------|
| 1 | [CAD Precision](./docs/eklentiler/cad-precision.md) | CAD / Modelleme | 4.0+ | `.py` | Parametrik şekiller, fillet/chamfer, hassas delik ve boolean, ölçü HUD'u |
| 2 | [Mimar Atölyesi](./docs/eklentiler/mimar-atolyesi.md) | Mimarlık | 3.6+ | `.py` | Kat yönetimi, duvar/oda/döşeme, kapı-pencere, merdiven, çatı, DXF |
| 3 | [Tesisat Pro](./docs/eklentiler/tesisat-pro.md) | Su & Elektrik (MEP) | 3.6+ | `.py` | Fareyle hat çizimi, 60+ eleman, otomatik dirsek, metraj CSV |
| 4 | [PBR Master](./docs/eklentiler/pbr-master.md) | Malzeme / Doku | 3.0+ | `.py` | UV, texture, fırça boyama, HDR, web'den PBR indirme, bake |
| 5 | [Hizala Pro](./docs/eklentiler/hizala-pro.md) | Hizalama | 4.2+ | `.zip` (Extension) | Akıllı taşıma, yüzeye hizalama, döndürme, kılavuz çizgileri |
| 6 | [Mekanik Parça Oluşturucu](./docs/eklentiler/mekanik-parca-olusturucu.md) | Mekanik | 4.2+ | `.zip` | Involüt dişli, cıvata, vida, somun, rulman, helisel yay |
| 7 | [PBR Asset Studio](./docs/eklentiler/pbr-asset-studio.md) | Malzeme / Asset | 4.0+ | `.zip` | Kütüphane tarama, PBR kurulum, HDRI dünya, `.blend` asset, temizlik |
| 8 | [QuickMaterial Pro](./docs/eklentiler/quickmaterial-pro.md) | Malzeme | 4.5+ | `.zip` | `Q` pie menü, palet, preset, texture kütüphanesi, gerçek ölçek |

> **Kısa seçim rehberi:** Mimari proje → **Mimar Atölyesi**, tesisat projesi → **Tesisat Pro**,
> mekanik parça → **Mekanik Parça Oluşturucu**, genel CAD → **CAD Precision**,
> hizalama → **Hizala Pro**, malzeme ve doku → **QuickMaterial Pro** / **PBR Master** / **PBR Asset Studio**.

---

## Hızlı kurulum

### Tek dosyalık eklentiler (`.py`)

1. Blender'ı açın.
2. **Edit ▸ Preferences ▸ Add-ons** bölümüne gidin.
3. Sağ üstteki menüden **Install from Disk...** (Blender 4.0–4.1'de **Install...**) seçin.
4. İlgili `.py` dosyasını seçin (ör. `addons/cad_precision/CAD_FULL.py`).
5. Listede eklentinin adını bulup yanındaki kutuyu işaretleyerek etkinleştirin.
6. **3D Görünüm**'de `N` tuşuna basıp ilgili sekmeyi açın.

### ZIP paketleri

1. **Edit ▸ Preferences ▸ Add-ons** ▸ **Install from Disk...** yolunu izleyin.
2. ZIP dosyasını seçin (ör. `addons/quickmaterial_pro/quickmaterial_pro.zip`).
3. Eklentiyi etkinleştirin. ZIP'in içinde klasörün kendisi bulunmalıdır:
   `quickmaterial_pro.zip/quickmaterial_pro/__init__.py`.

> **Blender 4.2+ notu:** `hizala_pro` paketi `blender_manifest.toml` içeren bir **Blender Extension**'dır.
> **Edit ▸ Preferences ▸ Get Extensions** sayfasındaki açılır menüden **Install from Disk...** ile de kurabilirsiniz.

Kurulum dosyalarının tam listesi ve paket türleri: [addons/README.md](./addons/README.md).

### Kurulum sonrası

| Eklenti | Arayüz konumu |
|---------|----------------|
| CAD Precision | 3D Görünüm ▸ `N` ▸ **CAD Precision** |
| Mimar Atölyesi | 3D Görünüm ▸ `N` ▸ **Mimar** |
| Tesisat Pro | 3D Görünüm ▸ `N` ▸ **Tesisat** |
| PBR Master | 3D Görünüm ▸ `N` ▸ **PBR Master** |
| Hizala Pro | 3D Görünüm üst çubuğu ▸ **Hizala** / `N` ▸ **Hizala** / `Shift+Alt+A` |
| Mekanik Parça Oluşturucu | 3D Görünüm ▸ `N` ▸ **Mekanik Parça** / `Shift+A` ▸ **Mesh ▸ Mekanik Parça** |
| PBR Asset Studio | 3D Görünüm ▸ `N` ▸ **PBR Studio** |
| QuickMaterial Pro | 3D Görünüm ▸ `Q` / `N` ▸ **QuickMaterial** |

---

## Eklenti detayları

### 1. CAD Precision

**Hassas CAD modelleme ve ölçülendirme.**

- Parametrik temel şekiller (kutu, silindir, küre, koni, torus vb.) ve birim ön ayarları (mm, cm, m, inç, ft).
- Fillet / chamfer, mesh temizleme, çoğaltma ve dizi (array) araçları.
- Fareyle yüzeye delik çizme, önizleme ve boolean kesim.
- Montaj hizalama / yapıştırma, birleştirme (union) ve kesici yönetimi.
- Canlı ölçü HUD'u ve sahne birimine duyarlı gösterim.

**Kullanım alanı:** Parça modelleme, prototip, 3D baskı öncesi hazırlık, teknik modelleme.
**Ayrıntılar:** [docs/eklentiler/cad-precision.md](./docs/eklentiler/cad-precision.md)

---

### 2. Mimar Atölyesi

**Uçtan uca mimari proje üretimi.**

- Kat yönetimi: kat ekleme, kopyalama, silme ve görünürlük.
- Duvar, dikdörtgen oda ve otomatik döşeme çizimi; aks sistemi ve kolonlar.
- Kapı / pencere yerleştirme (iç kapı, giriş, balkon, pencere, vitrin vb.).
- Merdiven, çatı (beşik vb.), arazi/çim, ağaç ve mobilya üretimi.
- Hazır malzeme kütüphanesi, ölçülendirme ve alan cetveli.
- Kamera, güneş/gökyüzü, render ayarları ve tüm kameralardan toplu render.
- Planı **DXF** olarak dışa aktarma ve alan bazlı **otomatik ev** oluşturma.

**Kullanım alanı:** Konsept mimari, iç mekân yerleşimi, hızlı kütle ve plan çalışmaları.
**Ayrıntılar:** [docs/eklentiler/mimar-atolyesi.md](./docs/eklentiler/mimar-atolyesi.md)

---

### 3. Tesisat Pro

**Su ve elektrik tesisatı için çizim + metraj.**

- Fareyle boru/hat çizimi; çap, et kalınlığı, malzeme ve hat tipi seçimi.
- Çizerken canlı kılavuz ölçü çizgisi ve uzunluk etiketi; klavyeden tam uzunluk girişi.
- `X / Y / Z` eksen kilidi, açı ve ızgara yakalama, boru ucu/port yakalama.
- Köşelerde otomatik dirsek; duvar, tavan ve zemine otomatik yerleştirme.
- 60'a yakın hazır su ve elektrik elemanı (vana, lavabo, klozet, kombi, priz, anahtar, pano, aydınlatma vb.).
- Metraj (malzeme listesi) ve **CSV** dışa aktarma.

**Kullanım alanı:** Mekanik/elektrik tesisat şemaları, metraj çıkarma, koordinasyon modelleri.
**Ayrıntılar:** [docs/eklentiler/tesisat-pro.md](./docs/eklentiler/tesisat-pro.md)

---

### 4. PBR Master

**Doku ve malzeme üretim seti.**

- Smart UV / hızlı UV oluşturma, texture atama.
- Çoklu PNG'den PBR set kurma; PBR ayarlarını tek tıkla uygulama.
- Texture Paint ile fırça boyama ve fırça ayarları.
- HDRI'yi dünyaya bağlama (environment).
- Web'den PBR indirip uygulama, PBR kaynak sitesini açma.
- Triplanar (box) mapping, nesne varyasyonu, görsel paketleme/kaydetme/yeniden yükleme.
- Eksik dosya raporu, texture dışa aktarma, Cycles displacement ve **bake**.

**Kullanım alanı:** Materyal hazırlama, doku üretimi, hızlı PBR kurulumu, asset hazırlığı.
**Ayrıntılar:** [docs/eklentiler/pbr-master.md](./docs/eklentiler/pbr-master.md)

---

### 5. Hizala Pro

**Nesne hizalama, yapıştırma, konumlandırma ve döndürme.**

- Aktif (son seçilen) nesneyi referans alarak diğer nesneleri hizalama.
- **Akıllı Taşı** (`Shift+Alt+G`): köşe, kenar ortası, yüz merkezi ve merkez noktalarına yapışma; renkli kılavuz çizgileri.
- Fare ile taşıma, tıkla onayla, `Esc` / sağ tık iptal; `X/Y/Z` eksen ve `Shift+X/Y/Z` düzlem kilidi.
- `S` yapışma, `A` eksen hizalama, `G` kılavuz, `Q` tutma noktası, `Ctrl` ızgara yapıştırma.
- `R` / `Shift+R` ile ayarlanabilir açıda döndürme; yüzeye dik hizalama, aktif nesneye baktırma.
- Yüzer panel, `N` kenar çubuğu sekmesi ve ayrı pencere desteği.

**Kullanım alanı:** Sahne yerleşimi, mimari/mekanik montaj, hassas konumlandırma.
**Ayrıntılar:** [docs/eklentiler/hizala-pro.md](./docs/eklentiler/hizala-pro.md)

---

### 6. Mekanik Parça Oluşturucu

**Parametrik mekanik parça üreteci.**

- Düz, helisel ve konik dişli; gerçek involüt diş profili.
- Cıvata (altıgen, alyan, havşa başlı), vida (yıldız, düz, Pozidriv, Torx, alyan, kare).
- Altıgen / kelebek somun, sabit bilyalı rulman, helisel basma yayı.
- Parametreler **mm** cinsinden; nesneler sahneye metre ölçeğinde eklenir.
- Hazır PBR materyaller ve `Shift+A` menüsünden hızlı erişim.
- Tüm geometri `bmesh` ile üretilir; harici kütüphane gerekmez.

**Kullanım alanı:** Mekanik tasarım, ürün görselleştirme, teknik illüstrasyon, baskı prototipi.
**Ayrıntılar:** [docs/eklentiler/mekanik-parca-olusturucu.md](./docs/eklentiler/mekanik-parca-olusturucu.md)

---

### 7. PBR Asset Studio

**Texture, PBR, HDRI ve asset yönetimi.**

- Kütüphane klasörünü tarama; Poly Haven, ambientCG ve Quixel benzeri dosya adlarını tanıma.
- Klasördeki haritalardan tek tıkla Principled BSDF materyali kurma.
- `NormalDX` için yeşil kanalı otomatik çevirme; AO'yu base color'a çarpma.
- HDRI'yi World'e bağlama; güç, Z döndürme ve arka plan görünürlüğü.
- `.blend` asset'lerini Link/Append ile içeri alma.
- Orphan (0 kullanıcı) veri tarama ve temizleme, Smart UV ve Mapping araçları.
- Displacement modu ve düzenli kütüphane yapısı desteği.

**Kullanım alanı:** Asset kütüphanesi yönetimi, hızlı PBR materyal kurulumu, sahne temizliği.
**Ayrıntılar:** [docs/eklentiler/pbr-asset-studio.md](./docs/eklentiler/pbr-asset-studio.md)

---

### 8. QuickMaterial Pro

**Hızlı malzeme oluşturma, renk atama ve görsel doku kaplama.**

- `Q` pie menüsü: palet, image texture, yeni materyal, presetler, yüzey ayarları, kopyalama, boyama, araçlar.
- 24 renkli palet, favoriler ve sahne renk seçici.
- 12 yerleşik malzeme preseti (ahşap, metal, altın, cam, plastik, beton, kumaş, seramik, kauçuk, sıva, tuğla, emissive) + kendi presetleriniz.
- Base Color, Roughness, Metallic, Normal, Alpha, Displacement ve Emission kanalları.
- Sürükle-bırak görsel, texture kütüphanesi, UV veya Box projeksiyon.
- Gerçek ölçekli texture (ör. 0.25 × 0.065 m tuğla), tekrar kırma (break repetition).
- Klasör/ZIP'ten PBR paketi kurma, malzeme yöneticisi, kullanılmayanları temizleme.
- Fırça presetleri ve texture paint desteği; Türkçe arayüz.

**Kullanım alanı:** Hızlı materyal iterasyonu, mimari görselleştirme, doku kaplama, malzeme kütüphanesi.
**Ayrıntılar:** [docs/eklentiler/quickmaterial-pro.md](./docs/eklentiler/quickmaterial-pro.md)

---

## Uyumluluk matrisi

| Eklenti | Sürüm | Min. Blender | Önerilen | Paket türü |
|---------|-------|--------------|----------|------------|
| CAD Precision | 1.5.0 | 4.0 | 4.2+ | Tek dosya `.py` |
| Mimar Atölyesi | 1.0.0 | 3.6 | 4.0+ | Tek dosya `.py` |
| Tesisat Pro | 1.0.0 | 3.6 | 4.0+ | Tek dosya `.py` |
| PBR Master | 1.3.0 | 3.0 | 3.6+ | Tek dosya `.py` |
| Hizala Pro | 1.2.1 | 4.2 | 4.5+ | Extension `.zip` |
| Mekanik Parça Oluşturucu | 1.1.0 | 4.2 | 4.5+ | Klasör `.zip` |
| PBR Asset Studio | 1.0.0 | 4.0 | 4.2+ | Klasör `.zip` |
| QuickMaterial Pro | 1.2.0 | 4.5 | 4.5 LTS | Klasör `.zip` |

> Eklentilerin `bl_info` / `blender_manifest.toml` üzerindeki kendi sürüm ve minimum Blender bilgileri esastır.
> Farklı Blender sürümlerinde kurmadan önce test sahnesinde denemeniz önerilir.

---

## Depo yapısı

```text
.
├── README.md
├── LICENSE
├── CHANGELOG.md
├── CONTRIBUTING.md
├── .editorconfig
├── .gitignore
├── .github/
│   ├── workflows/
│   │   └── validate.yml
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.md
│   │   └── feature_request.md
│   └── PULL_REQUEST_TEMPLATE.md
├── addons/
│   ├── README.md
│   ├── cad_precision/
│   │   └── CAD_FULL.py
│   ├── mimar_atolyesi/
│   │   └── mimar_atolyesi.py
│   ├── tesisat_pro/
│   │   └── tesisat_pro.py
│   ├── pbr_master/
│   │   └── pbr_master_addon_v1_3.py
│   ├── hizala_pro/
│   │   └── hizala_pro-1.2.1.zip
│   ├── mekanik_parca_olusturucu/
│   │   └── mekanik_parca_olusturucu.zip
│   ├── pbr_asset_studio/
│   │   └── pbr_asset_studio.zip
│   └── quickmaterial_pro/
│       └── quickmaterial_pro.zip
├── docs/
│   ├── kurulum.md
│   ├── uyumluluk.md
│   ├── github-yayinlama.md
│   ├── gorseller/
│   │   ├── README.md
│   │   └── kapak.svg
│   └── eklentiler/
│       ├── cad-precision.md
│       ├── mimar-atolyesi.md
│       ├── tesisat-pro.md
│       ├── pbr-master.md
│       ├── hizala-pro.md
│       ├── mekanik-parca-olusturucu.md
│       ├── pbr-asset-studio.md
│       └── quickmaterial-pro.md
└── tools/
    ├── check_links.py
    └── package_addons.py
```

**Depoyu klonlama:**

```bash
git clone https://github.com/emrullahalkac72-beep/blender-eklenti-koleksiyonu.git
```

---

## Paketleme ve doğrulama

Depo, yayın öncesi doğrulama ve paketleme betikleri içerir:

```bash
python tools/check_links.py             # Markdown bağlantılarını denetler
python tools/package_addons.py --check  # Eklenti meta verilerini ve ZIP yapısını doğrular
python tools/package_addons.py          # dist/ altında yayın paketleri ve SHA256 üretir
```

- `dist/` klasörü sürüm kontrolüne eklenmez; GitHub Releases'e yüklenmek üzere üretilir.
- Paketler `dist/<eklenti>-<sürüm>.(py|zip)` biçiminde adlandırılır.
- `dist/SHA256SUMS.txt` indirilen dosyaların bütünlüğünü doğrulamak için kullanılabilir.
- CI (`.github/workflows/validate.yml`) her push ve pull request'te aynı kontrolleri çalıştırır.

---

## GitHub'a yayınlama

Ayrıntılı adımlar için [docs/github-yayinlama.md](./docs/github-yayinlama.md) sayfasına bakın.

1. GitHub'da **boş** bir depo oluşturun (README, `.gitignore` veya lisans eklemeyin).
2. Yerel depoya `origin` uzak adresini ekleyin.
3. `main` dalını gönderin.
4. İlk sürümü (`v1.0.0`) `dist/` paketleriyle yayınlayın.

```bash
git remote add origin https://github.com/emrullahalkac72-beep/blender-eklenti-koleksiyonu.git
git branch -M main
git push -u origin main
```

> Depo adı farklıysa `origin` adresini kendi GitHub depo adresinizle değiştirin.
> GitHub CLI kullanıyorsanız `gh repo create` ve `gh release create` komutları aynı işi tek adımda yapar.

---

## Sık sorulan sorular

**Eklentiler birlikte çalışır mı?**
Evet. Her eklenti kendi panelini ve kayıtlarını ayrı tutar. Yalnızca **PBR Master**, **PBR Asset Studio**
ve **QuickMaterial Pro** benzer işler yapar; isterseniz yalnızca birini etkin bırakabilirsiniz.

**Hangi eklentiyi seçmeliyim?**
Genel modelleme için **CAD Precision**, bina için **Mimar Atölyesi**, tesisat için **Tesisat Pro**,
mekanik parçalar için **Mekanik Parça Oluşturucu** ile başlayın. Malzeme tarafında hız için
**QuickMaterial Pro**, doku/asset kütüphanesi için **PBR Asset Studio**, web'den PBR ve bake için
**PBR Master** uygundur.

**Türkçe arayüz nasıl açılır?**
Blender'da **Edit ▸ Preferences ▸ Interface ▸ Translation** bölümünde *Language* olarak **Türkçe**'yi
seçip **Interface** kutusunu işaretleyin. Eklentilerin çoğu Türkçe etiketlerle gelir.

**Bir eklenti görünmüyor / hata veriyor.**
Blender sürümünüzün minimum sürümü karşıladığından emin olun, **Reload Scripts** (F3) çalıştırın ve
`Window ▸ Toggle System Console` çıktısındaki hatayı kontrol edin. Sorun devam ederse bir issue açın.

**Güncelleme nasıl yapılır?**
Yeni `.py` veya `.zip` dosyasını aynı yöntemle yeniden kurun. Mevcut sürümün üzerine yazılır;
sahne verileriniz ve kullanıcı presetleriniz korunur.

---

## Katkı ve geri bildirim

- Hata bildirimi ve özellik istekleri için **Issues** bölümünü kullanın.
- Katkı sağlamak için [CONTRIBUTING.md](./CONTRIBUTING.md) dosyasına göz atın.
- Yeni sürüm notları [CHANGELOG.md](./CHANGELOG.md) dosyasında tutulur.

---

## Lisans

Bu depodaki eklentiler aksi belirtilmedikçe **GPL-3.0-or-later** lisansı ile paylaşılmaktadır.
Ayrıntılar için [LICENSE](./LICENSE) dosyasına bakın. Her eklentinin kendi `bl_info` /
`blender_manifest.toml` alanındaki lisans ve yazar bilgisi önceliklidir.

---

**Hazırlayan:** Emrullah ALKAÇ
Blender 4.x ile geliştirilmiş ve test edilmiştir.
