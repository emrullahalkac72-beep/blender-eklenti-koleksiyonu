# PBR Master

> UV, doku, PBR materyal, fırça boyama ve HDR yönetimi için bütünleşik set.

| | |
|---|---|
| **Sürüm** | 1.3.0 |
| **Minimum Blender** | 3.0 |
| **Kategori** | Material |
| **Arayüz** | 3D Görünüm ▸ `N` ▸ **PBR Master** |
| **Paket** | Tek dosya: [`pbr_master_addon_v1_3.py`](../../addons/pbr_master/pbr_master_addon_v1_3.py) |
| **Lisans** | GPL-3.0-or-later |

## Genel bakış

PBR Master; UV üretiminden texture atamaya, fırça ile boyamadan çoklu PNG'den PBR set kurmaya,
HDRI eklemeden web'den PBR indirmeye ve Cycles bake'e kadar malzeme iş akışını tek panelde toplar.
Hızlı materyal hazırlamak ve doku üretmek isteyen kullanıcılar için uygundur.

## Özellikler

- **UV:** Smart UV Project ve hızlı (Simple) UV oluşturma.
- **Texture:** görsel atama, çoklu PNG'den PBR set kurma, kanal bazlı bağlantı.
- **Boyama:** Texture Paint moduna geçiş ve fırça ayarlarını uygulama.
- **PBR ayarları:** Principled BSDF değerlerini tek tıkla uygulama.
- **HDRI:** environment olarak dünyaya bağlama.
- **Hazır setler:** PBR setini material olarak içeri aktarma, preset uygulama.
- **Web:** PBR kaynak sitesini açma, web'den PBR indirip uygulama.
- **Mapping:** triplanar (box) mapping ve nesne varyasyonu.
- **Görsel yönetimi:** tüm görselleri paketleme, değişenleri kaydetme, yeniden yükleme,
  eksik dosyaları raporlama, texture'ları dışa aktarma.
- **İleri:** Cycles displacement kurulumu ve PBR setini bake etme.

## Arayüz bölümleri

| Bölüm | İçerik |
|-------|--------|
| UV | Smart ve hızlı UV araçları |
| Texture / PBR | Görsel atama, PBR set kurma, kanal bağlantıları |
| Paint & Brush | Boyama modu ve fırça ayarları |
| Environment | HDRI ve dünya aydınlatması |
| Tools | Mapping, varyasyon, paketleme, raporlama, bake |
| Presets | Hazır materyal presetleri ve kopyalama |

## Kurulum

1. **Edit ▸ Preferences ▸ Add-ons ▸ Install from Disk...**
2. `addons/pbr_master/pbr_master_addon_v1_3.py` dosyasını seçin.
3. **PBR Master** eklentisini etkinleştirin.
4. 3D Görünüm'de `N` ▸ **PBR Master** sekmesini açın.

## Hızlı kullanım

1. Nesneyi seçin ve **UV Ekle** ile UV oluşturun.
2. **Texture Ata** veya **PBR Set Ata (Çoklu PNG)** ile haritaları bağlayın.
3. Gerekirse **Boyamaya Başla** ile texture paint moduna geçin.
4. **HDR'yi Sahneye Ekle** ile aydınlatmayı kurun.
5. **Triplanar Mapping**, **Varyasyon** ve **Bake** araçlarıyla son dokunuşları yapın.

## İpuçları

- PBR setlerinde Normal GL haritası tercih edin; Normal DX kullanıyorsanız kanal yönünü kontrol edin.
- Bake öncesi sahne render motorunu Cycles yapın ve yeterli örnekleme ayarlayın.
- Görselleri paketlemeden önce yolların geçerli olduğundan emin olun; eksik dosya raporu bunu doğrular.
- Displacement gerçek yer değiştirme istiyorsa yeterli subdivision seviyesi gerekir.

## Dosya

- [`addons/pbr_master/pbr_master_addon_v1_3.py`](../../addons/pbr_master/pbr_master_addon_v1_3.py)
