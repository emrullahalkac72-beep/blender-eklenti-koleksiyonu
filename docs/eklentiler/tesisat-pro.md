# Tesisat Pro

> Blender için su ve elektrik tesisatı çizim, yerleştirme ve metraj eklentisi.

| | |
|---|---|
| **Sürüm** | 1.0.0 |
| **Minimum Blender** | 3.6 |
| **Kategori** | 3D View / MEP |
| **Arayüz** | 3D Görünüm ▸ `N` ▸ **Tesisat** |
| **Paket** | Tek dosya: [`tesisat_pro.py`](../../addons/tesisat_pro/tesisat_pro.py) |
| **Lisans** | GPL-3.0-or-later |

## Genel bakış

Tesisat Pro, su ve elektrik tesisatı hatlarını fareyle çizmeyi, hazır elemanları yüzeylere
otomatik yerleştirmeyi ve malzeme metrajı çıkarmayı sağlar. Mekanik/elektrik ön tasarım,
koordinasyon ve keşif-metraj çalışmaları için geliştirilmiştir.

## Özellikler

- **Hat çizimi:** boru ve kablo hatlarını fareyle çizme; çap, et kalınlığı, malzeme ve hat tipi.
- **Canlı ölçü:** çizerken kılavuz ölçü çizgisi ve uzunluk etiketi.
- **Klavyeden uzunluk:** örneğin `2` yazıp `Enter` ile tam 2 m ilerleme.
- **Eksen ve yakalama:** `X / Y / Z` eksen kilidi, açı yakalama, ızgara yakalama.
- **Port yakalama:** boru uçlarına ve parça ağızlarına otomatik yapışma.
- **Otomatik dirsek:** köşelerde dirsek oluşturma.
- **Hazır elemanlar:** 60'a yakın su ve elektrik tesisatı elemanı.
- **Otomatik yerleştirme:** duvar, tavan ve zemin yüzeyine göre yönlendirme.
- **Metraj:** malzeme listesi çıkarma ve **CSV** olarak dışa aktarma.

## Hazır eleman kategorileri

- **Su:** vana, lavabo, klozet + rezervuar, sifon, batarya, duvar bataryası, kombi ve benzeri.
- **Elektrik:** topraklı priz, ikili priz, etanj priz, USB priz, aplik, sigorta panosu, TV/data prizi,
  anahtar ve aydınlatma elemanları.
- **Hat altyapısı:** PPR/PEX/bakır/galvaniz/çelik/PVC/PE borular, NYM/NYA kablolar, kanal ve tava ölçüleri.

## Arayüz bölümleri

| Panel | İçerik |
|-------|--------|
| Su Tesisatı | Su hattı tipleri, boru ve su elemanları |
| Elektrik Tesisatı | Kablo/kanal/tava ve elektrik elemanları |
| Çizim & Yakalama Ayarları | Eksen, açı, ızgara ve port yakalama |
| Araçlar & Metraj | Seçili güncelleme, metraj, CSV, görünürlük, kılavuz |

## Kurulum

1. **Edit ▸ Preferences ▸ Add-ons ▸ Install from Disk...**
2. `addons/tesisat_pro/tesisat_pro.py` dosyasını seçin.
3. **Tesisat Pro** eklentisini etkinleştirin.
4. 3D Görünüm'de `N` ▸ **Tesisat** sekmesini açın.

## Hızlı kullanım

1. **Su Tesisatı** veya **Elektrik Tesisatı** panelinden hat tipini ve malzemeyi seçin.
2. **Hat / Boru Çiz** aracıyla tıklayarak hattı çizin; uzunluğu klavyeden de girebilirsiniz.
3. Köşe noktalarında otomatik dirsek oluşur.
4. **Eleman Yerleştir** ile priz, vana, lavabo gibi parçaları duvar/tavan/zemine yerleştirin.
5. **Metraj** panelinden malzeme listesini alın, gerekirse **CSV** olarak aktarın.

## Kısayollar ve etkileşim

| Girdi | İşlev |
|-------|--------|
| `X` / `Y` / `Z` | Eksen kilidi |
| Sayı + `Enter` | Tam uzunluk girişi (metre) |
| `Esc` / sağ tık | İşlemi iptal etme |
| Yakalama anahtarları | Açı, ızgara ve port yakalamayı aç/kapat |

## İpuçları

- Metrajın doğru olması için hat tipi ve malzemeyi çizimden önce seçin.
- Duvara yerleşen elemanlar duvara dik, tavan elemanları tavana paralel yönlenir.
- Karmaşık projelerde hatları kat veya sistem bazında ayırmak, metraj ve görünürlük yönetimini kolaylaştırır.

## Dosya

- [`addons/tesisat_pro/tesisat_pro.py`](../../addons/tesisat_pro/tesisat_pro.py)
