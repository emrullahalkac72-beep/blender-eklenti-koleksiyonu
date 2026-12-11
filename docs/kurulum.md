# Kurulum Kılavuzu

Bu depodaki eklentiler iki biçimde gelir:

| Biçim | Örnek | Kurulum yöntemi |
|-------|-------|-----------------|
| Tek dosya `.py` | `CAD_FULL.py` | Add-ons ▸ Install from Disk |
| Klasör `.zip` | `quickmaterial_pro.zip` | Add-ons ▸ Install from Disk |
| Extension `.zip` | `hizala_pro-1.2.1.zip` | Get Extensions ▸ Install from Disk |

> Blender 4.2 ve sonrasında **Install...** düğmesi **Install from Disk...** olarak değişti.
> Menü konumu sürüme göre küçük farklılıklar gösterebilir.

---

## 1. Tek dosyalık eklentiler

1. Blender'ı açın.
2. **Edit ▸ Preferences** (Tercihler) penceresini açın.
3. **Add-ons** sekmesine gidin.
4. Sağ üstteki açılır menüden **Install from Disk...** seçin.
5. Depodaki ilgili `.py` dosyasını seçin:
   - `addons/cad_precision/CAD_FULL.py`
   - `addons/mimar_atolyesi/mimar_atolyesi.py`
   - `addons/tesisat_pro/tesisat_pro.py`
   - `addons/pbr_master/pbr_master_addon_v1_3.py`
6. Listede eklentinin adını bulun ve yanındaki kutuyu işaretleyin.
7. Tercihler penceresini kapatın ve 3D Görünüm'de `N` tuşuna basın.

---

## 2. ZIP paketleri

1. **Edit ▸ Preferences ▸ Add-ons** bölümüne gidin.
2. **Install from Disk...** ile ZIP dosyasını seçin:
   - `addons/mekanik_parca_olusturucu/mekanik_parca_olusturucu.zip`
   - `addons/pbr_asset_studio/pbr_asset_studio.zip`
   - `addons/quickmaterial_pro/quickmaterial_pro.zip`
3. Eklentiyi listede etkinleştirin.
4. Bazı eklentiler ilk açılışta klasör yolu ister (ör. PBR Asset Studio kütüphane klasörü).
   Tercihlerden ilgili yolu seçin.

> ZIP'in içinde eklenti klasörünün kendisi bulunmalıdır:
> `quickmaterial_pro.zip/quickmaterial_pro/__init__.py`.
> ZIP'in içinde doğrudan `__init__.py` varsa Blender paketi tanımayabilir.

---

## 3. Blender Extension paketi (Hizala Pro)

`hizala_pro` paketi `blender_manifest.toml` içerir ve **Blender 4.2+** için bir Extension'dır.

1. **Edit ▸ Preferences ▸ Get Extensions** sayfasını açın.
2. Sağ üstteki açılır menüden **Install from Disk...** seçin.
3. `addons/hizala_pro/hizala_pro-1.2.1.zip` dosyasını seçin.
4. **Hizala Pro**'yu etkinleştirin.

Alternatif olarak **Add-ons ▸ Install from Disk...** yöntemi de çoğu sürümde çalışır.

---

## 4. Etkinleştirme ve arayüz

Kurulumdan sonra eklentiler şu konumlarda görünür:

| Eklenti | Konum |
|---------|-------|
| CAD Precision | 3D Görünüm ▸ `N` ▸ **CAD Precision** |
| Mimar Atölyesi | 3D Görünüm ▸ `N` ▸ **Mimar** |
| Tesisat Pro | 3D Görünüm ▸ `N` ▸ **Tesisat** |
| PBR Master | 3D Görünüm ▸ `N` ▸ **PBR Master** |
| Hizala Pro | Üst çubuk **Hizala**, `N` ▸ **Hizala**, `Shift+Alt+A` |
| Mekanik Parça Oluşturucu | `N` ▸ **Mekanik Parça**, `Shift+A` ▸ **Mesh** |
| PBR Asset Studio | 3D Görünüm ▸ `N` ▸ **PBR Studio** |
| QuickMaterial Pro | `Q` pie menü, `N` ▸ **QuickMaterial** |

`N` paneli görünmüyorsa 3D Görünüm'de fare imleci viewport üzerindeyken `N` tuşuna basın.

---

## 5. Türkçe arayüz

Blender'ın kendi çevirisi için:

1. **Edit ▸ Preferences ▸ Interface** bölümüne gidin.
2. **Translation ▸ Language** olarak **Türkçe** seçin.
3. **Interface** kutusunu işaretleyin.

Eklentilerin çoğu zaten Türkçe etiketlerle gelir; bu ayar Blender'ın yerleşik metinlerini çevirir.

---

## 6. Güncelleme

1. Yeni `.py` veya `.zip` dosyasını indirin.
2. Aynı kurulum adımlarını uygulayın; Blender mevcut sürümün üzerine yazar.
3. Blender'ı yeniden başlatın veya `F3 ▸ Reload Scripts` çalıştırın.

Kullanıcı presetleri (ör. QuickMaterial Pro presetleri) Blender yapılandırma klasöründe tutulur ve
güncellemeden etkilenmez.

---

## 7. Kaldırma

1. **Edit ▸ Preferences ▸ Add-ons** listesinde eklentiyi bulun.
2. Kutunun işaretini kaldırın.
3. Sağ üstteki menüden **Remove** ile paketi kaldırın (varsa).

Sahnedeki nesneler ve materyaller eklenti kaldırıldığında silinmez; yalnızca eklenti arayüzü kalkar.

---

## 8. Sorun giderme

| Belirti | Çözüm |
|---------|-------|
| Eklenti listede görünmüyor | Blender sürümünüzün minimum sürümü karşıladığını kontrol edin. |
| Panel görünmüyor | `N` panelini açın, doğru sekmeyi seçin; `Reload Scripts` deneyin. |
| Kurulum hatası | ZIP iç yapısını kontrol edin (klasör + `__init__.py`). |
| Çalışma zamanı hatası | `Window ▸ Toggle System Console` çıktısını inceleyin. |
| Eklentiler çakışıyor | Benzer işlevli malzeme eklentilerinden yalnızca birini etkin bırakın. |

Hata devam ederse depodaki **Issues** bölümünde issue açarken Blender sürümünüzü, işletim sisteminizi,
eklenti sürümünü ve konsol çıktısını ekleyin.

---

## 9. Depoyu klonlama

```bash
git clone https://github.com/emrullahalkac72-beep/blender-eklenti-koleksiyonu.git
```

Kurulumdan sonra dosyaları doğrudan Blender'a göstermek yerine **Install from Disk...** ile
kopyalayın; böylece Blender eklentiyi kendi yapılandırma klasörüne alır.
