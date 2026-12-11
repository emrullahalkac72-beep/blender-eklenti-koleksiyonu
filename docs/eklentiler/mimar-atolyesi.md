# Mimar Atölyesi

> Blender için uçtan uca mimari proje üretim eklentisi.

| | |
|---|---|
| **Sürüm** | 1.0.0 |
| **Minimum Blender** | 3.6 |
| **Kategori** | Add Mesh / Mimarlık |
| **Arayüz** | 3D Görünüm ▸ `N` ▸ **Mimar** |
| **Paket** | Tek dosya: [`mimar_atolyesi.py`](../../addons/mimar_atolyesi/mimar_atolyesi.py) |
| **Lisans** | GPL-3.0-or-later |

## Genel bakış

Mimar Atölyesi; kat yönetiminden duvar, oda ve döşeme çizimine, kapı-pencere yerleşiminden
merdiven, çatı ve mobilyaya, ölçülendirmeden render ve DXF çıktısına kadar mimari iş akışının
büyük bölümünü tek panelde toplar. Hızlı konsept çalışmaları ve iç mekân yerleşimleri için uygundur.

## Özellikler

- **Proje & katlar:** kat ekleme, kopyalama, silme, görünürlük; metrik + plan görünümü hazırlığı.
- **Duvar, oda, döşeme:** duvar çizimi, dikdörtgen oda, kat sınırına göre otomatik döşeme.
- **Strüktür:** kolon ve aks sistemi oluşturma.
- **Kapı & pencere:** iç kapı, giriş kapısı, balkon kapısı, pencere, küçük pencere, vitrin.
- **Düşey sirkülasyon:** merdiven ekleme.
- **Çatı:** beşik ve benzeri çatı türleri, eğim, saçak ve kalınlık ayarları.
- **Çevre:** arazi/çim zemini, ağaç ekleme.
- **Mobilya & donatı:** hazır mobilya üretimi.
- **Malzemeler:** duvar, beton, ahşap, parke, cam, metal, seramik, granit, kumaş vb. hazır materyaller.
- **Ölçü & alan:** seçili duvarları ölçülendirme, alan cetveli çıkarma.
- **Kamera & render:** kamera oluşturma, güneş/gökyüzü kurulumu, render ayarları, tüm kameralardan render.
- **DXF:** planı DXF olarak dışa aktarma.
- **Otomatik ev:** kat başına alan, en/boy oranı, kat sayısı, duvar kalınlıkları, merdiven ve çatı
  seçenekleriyle alan bazlı ev üretimi.

## Arayüz bölümleri

| Panel | İçerik |
|-------|--------|
| Proje & Katlar | Kat yönetimi ve proje hazırlığı |
| Çizim: Duvar, Oda, Döşeme | Duvar/oda/döşeme ve aks-kolon |
| Kapı & Pencere | Açıklık yerleştirme |
| Merdiven, Çatı, Çevre | Düşey sirkülasyon ve dış kabuk |
| Mobilya & Donatı | İç mekân nesneleri |
| Malzemeler | Hazır malzeme atama |
| Ölçü & Alan | Ölçülendirme ve alan cetveli |
| Kamera, Render, DXF | Sunum ve çıktı |
| Otomatik Ev | Alan bazlı hızlı ev üretimi |

## Kurulum

1. **Edit ▸ Preferences ▸ Add-ons ▸ Install from Disk...**
2. `addons/mimar_atolyesi/mimar_atolyesi.py` dosyasını seçin.
3. **Mimar Atölyesi** eklentisini etkinleştirin.
4. 3D Görünüm'de `N` ▸ **Mimar** sekmesini açın.

## Hızlı kullanım

1. **Proje & Katlar** panelinde projeyi hazırlayın ve ilk katı oluşturun.
2. **Çizim** panelinden duvarları ve odaları çizin; gerekirse otomatik döşeme ekleyin.
3. **Kapı & Pencere** ile açıklıkları yerleştirin.
4. **Merdiven, Çatı, Çevre** ve **Mobilya** panelleriyle yapıyı tamamlayın.
5. **Malzemeler** ile yüzeyleri atayın.
6. **Ölçü & Alan** ile ölçülendirin; **Kamera, Render, DXF** ile sunum ve çıktı alın.

## İpuçları

- Kat kopyalama, üst katları hızlıca çoğaltmak için en pratik yoldur.
- Otomatik döşeme, oda/kat sınırlarının kapalı olmasına ihtiyaç duyar.
- DXF çıktısından önce plan görünümüne geçmek ve birim ayarını kontrol etmek önerilir.
- Malzeme atamaları, render öncesi sahne görünümünü büyük ölçüde hızlandırır.

## Dosya

- [`addons/mimar_atolyesi/mimar_atolyesi.py`](../../addons/mimar_atolyesi/mimar_atolyesi.py)
