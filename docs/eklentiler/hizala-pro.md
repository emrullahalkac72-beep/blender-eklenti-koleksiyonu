# Hizala Pro

> Nesne hizalama, yapıştırma, konumlandırma ve döndürme eklentisi.

| | |
|---|---|
| **Sürüm** | 1.2.1 |
| **Minimum Blender** | 4.2 |
| **Kategori** | 3D View / Object |
| **Arayüz** | Üst çubuk **Hizala** düğmesi, `N` ▸ **Hizala**, `Shift+Alt+A` |
| **Paket** | Extension: [`hizala_pro-1.2.1.zip`](../../addons/hizala_pro/hizala_pro-1.2.1.zip) |
| **Lisans** | GPL-3.0-or-later |

## Genel bakış

Hizala Pro, seçili nesneleri bir referans nesneye göre taşır, döndürür ve yüzeylere yapıştırır.
Özellikle mimari yerleşim, mekanik montaj ve sahne düzenlemede hassas konumlandırma sağlar.
Akıllı Taşı modu sayesinde nesneleri fareyle sürüklerken köşe, kenar ortası, yüz merkezi ve
merkez noktalarına anlık yapışma yapılabilir.

## Özellikler

- **Referans hizalama:** aktif (son seçilen) nesneyi referans alarak diğer seçilileri hizalama.
- **Akıllı Taşı:** köşe, kenar ortası, yüz merkezi ve merkez noktalarına yapışma.
- **Kılavuz çizgileri:** hizalanan nesneler arasında renkli rehber çizgiler ve yapışma işaretleri.
- **Eksen / düzlem kilidi:** `X`, `Y`, `Z` ve `Shift + X/Y/Z`.
- **Döndürme:** seçimi ayarlanabilir açıyla döndürme; eksen kilidi varsa o eksen, yoksa Z.
- **Yönlendirme:** nesne yönünü X/Y/Z'ye çevirme, aktif nesneye baktırma, yüze dik hizalama.
- **Dönüş temizleme:** dönüşü yuvarlama veya sıfırlama.
- **Çoklu arayüz:** yüzer panel, `N` kenar çubuğu sekmesi ve ayrı Blender penceresi.

## Arayüz ve kısayollar

| Girdi | İşlev |
|-------|--------|
| `Shift+Alt+A` | Hizala Pro yüzer panelini açma |
| `Shift+Alt+G` | Akıllı Taşı başlatma |
| `X` / `Y` / `Z` | Eksen kilidi |
| `Shift+X` / `Shift+Y` / `Shift+Z` | Düzlem kilidi |
| `S` | Yapışmayı aç/kapat |
| `A` | Eksen hizalamayı aç/kapat |
| `G` | Kılavuzları aç/kapat |
| `Q` | Tutma noktasını imlece en yakın noktaya alma |
| `Ctrl` (basılı) | Izgaraya yapıştırma |
| `R` / `Shift+R` | Seçimi döndürme |
| Sol tık | Taşımayı onaylama |
| `Esc` / sağ tık | İptal |

## Kurulum

### Blender Extensions üzerinden

1. **Edit ▸ Preferences ▸ Get Extensions** sayfasına gidin.
2. Sağ üstteki açılır menüden **Install from Disk...** seçin.
3. `addons/hizala_pro/hizala_pro-1.2.1.zip` dosyasını seçin.
4. **Hizala Pro** eklentisini etkinleştirin.

### Klasik Add-ons üzerinden

1. **Edit ▸ Preferences ▸ Add-ons ▸ Install from Disk...**
2. ZIP dosyasını seçin ve **Hizala Pro**'yu etkinleştirin.

## Hızlı kullanım

1. Hizalanacak nesneleri seçin; en son seçilen nesne referans olur.
2. Üst çubuktaki **Hizala** düğmesine veya `Shift+Alt+A` kısayoluna basın.
3. Eksen/düzlem kilidini belirleyin ve hizalama veya döndürme işlemini uygulayın.
4. Akıllı Taşı için `Shift+Alt+G` ile başlatın; fareyle taşıyıp sol tıkla onaylayın.

## İpuçları

- Referans her zaman **aktif nesne**dir; seçim sırası sonucu değiştirir.
- `Q` ile tutma noktasını imlece yaklaştırmak, hassas yerleşimi kolaylaştırır.
- Kılavuz çizgileri kalabalıksa `G` ile geçici olarak kapatabilirsiniz.
- Ayrı pencere modu, ikinci monitörde paneli açık tutmak için kullanışlıdır.

## Dosya

- [`addons/hizala_pro/hizala_pro-1.2.1.zip`](../../addons/hizala_pro/hizala_pro-1.2.1.zip)
