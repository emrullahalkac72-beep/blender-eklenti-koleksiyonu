# CAD Precision

> Blender için hassas CAD modelleme, ölçülendirme ve montaj eklentisi.

| | |
|---|---|
| **Sürüm** | 1.5.0 |
| **Minimum Blender** | 4.0 |
| **Kategori** | 3D View / Modelleme |
| **Arayüz** | 3D Görünüm ▸ `N` ▸ **CAD Precision** |
| **Paket** | Tek dosya: [`CAD_FULL.py`](../../addons/cad_precision/CAD_FULL.py) |
| **Lisans** | GPL-3.0-or-later |

## Genel bakış

CAD Precision, Blender'ın modelleme yeteneklerini ölçü birimi bilinci, parametrik şekiller,
fillet/chamfer, hassas delik ve boolean işlemleriyle genişletir. Özellikle parça modelleme,
prototip hazırlama ve 3D baskı öncesi teknik düzenleme için tasarlanmıştır.

## Özellikler

- **Birim yönetimi:** mm, cm, m, inç ve ft için tek tıkla sahne birimi ön ayarları.
- **Parametrik temel şekiller:** kutu, silindir, küre, koni, torus ve benzeri.
- **Çoğaltma ve dizi:** seçili nesneyi kopyalama, doğrusal/dairesel çoğaltma.
- **Serbest çizim:** fareyle çizim yaparak şekil oluşturma.
- **Düzenleme:** fillet, chamfer, mesh temizleme ve modifier uygulama.
- **Delik ve kesim:** fareyle yüzeye delik çizme, canlı önizleme, boolean kesim.
- **Montaj:** nesneleri hizalama/yapıştırma, union ile birleştirme, kesici koleksiyonu yönetimi.
- **Ölçü HUD'u:** sahne birimine duyarlı canlı ölçü göstergesi.

## Arayüz bölümleri

| Panel | İçerik |
|-------|--------|
| Temel Şekiller | Parametrik şekil oluşturma |
| Çoğaltma & Dizi | Kopyalama ve dizi araçları |
| Serbest Çizim | Fareyle şekil çizimi |
| Düzenle & Fillet | Fillet, chamfer, mesh temizleme |
| Kesim & Delikler | Delik çizimi, önizleme, boolean |
| Montaj & Boolean | Hizalama, birleştirme, kesici yönetimi |
| Araçlar & HUD | Birim, ölçü ve yardımcı araçlar |

## Kurulum

1. **Edit ▸ Preferences ▸ Add-ons ▸ Install from Disk...**
2. `addons/cad_precision/CAD_FULL.py` dosyasını seçin.
3. **CAD Precision** eklentisini etkinleştirin.
4. 3D Görünüm'de `N` tuşuna basıp **CAD Precision** sekmesini açın.

## Hızlı kullanım

1. **Araçlar & HUD** panelinden sahne biriminizi seçin (ör. mm).
2. **Temel Şekiller** ile başlangıç geometrisini oluşturun.
3. **Düzenle & Fillet** ile kenarları yumuşatın.
4. **Kesim & Delikler** ile delikleri fareyle yüzeye çizip boolean uygulayın.
5. **Montaj & Boolean** ile parçaları hizalayın veya birleştirin.
6. Ölçüleri HUD üzerinden doğrulayın.

## İpuçları

- Boolean öncesinde kesici geometrinin kapalı (manifold) olduğundan emin olun.
- Karmaşık modellerde işlem öncesi yedek alın; boolean sonuçları geri alınabilir olsa da
  mesh temizliği geri dönüşü zor değişiklikler yapabilir.
- Sahne birimini proje başında ayarlamak, ölçü HUD'u ve dışa aktarımlarda tutarlılık sağlar.

## Dosya

- [`addons/cad_precision/CAD_FULL.py`](../../addons/cad_precision/CAD_FULL.py)
