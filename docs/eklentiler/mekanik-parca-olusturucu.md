# Mekanik Parça Oluşturucu

> Parametrik dişli, cıvata, vida, somun, rulman ve yay üreteci.

| | |
|---|---|
| **Sürüm** | 1.1.0 |
| **Minimum Blender** | 4.2 |
| **Kategori** | Add Mesh / Mekanik |
| **Arayüz** | `N` ▸ **Mekanik Parça**, `Shift+A` ▸ **Mesh ▸ Mekanik Parça** |
| **Paket** | [`mekanik_parca_olusturucu.zip`](../../addons/mekanik_parca_olusturucu/mekanik_parca_olusturucu.zip) |
| **Lisans** | GPL-3.0-or-later |

## Genel bakış

Mekanik Parça Oluşturucu, yaygın makine elemanlarını parametrelerle ve gerçek geometriyle üretir.
Düz, helisel ve konik dişliler gerçek involüt diş profiline sahiptir; vidalar farklı baş ve diş
profilleriyle oluşturulabilir. Tüm geometri `bmesh` ile kurulur, harici kütüphane gerekmez.

## Üretilen parçalar

| Parça | Seçenekler |
|-------|------------|
| **Düz dişli (Spur)** | Involüt profil, diş sayısı, modül, kalınlık |
| **Helisel dişli (Helical)** | Helis açısı / balıksırtı |
| **Konik dişli (Bevel)** | Konik diş profili |
| **Cıvata (Bolt)** | Altıgen, alyan, havşa başlı |
| **Somun (Nut)** | Altıgen, kelebek |
| **Rulman (Bearing)** | Sabit bilyalı rulman |
| **Yay (Spring)** | Helisel basma yayı |
| **Vida (Screw)** | Yıldız, düz (tek çizgi), Pozidriv, Torx, alyan, kare |

## Özellikler

- Parametreler **mm** cinsindendir; nesneler sahneye **metre** ölçeğinde (1 mm = 0.001 m) eklenir.
- Gerçek involüt diş profili ve helisel vida dişi.
- Hazır PBR materyaller.
- Üretilen parçanın parametreleri nesneye JSON olarak yazılır; yeniden düzenlemeye uygundur.
- `Shift+A` menüsünden hızlı erişim.
- Tek dosyalık, bağımsız kurulum.

## Kurulum

1. **Edit ▸ Preferences ▸ Add-ons ▸ Install from Disk...**
2. `addons/mekanik_parca_olusturucu/mekanik_parca_olusturucu.zip` dosyasını seçin.
3. **Mekanik Parça Oluşturucu** eklentisini etkinleştirin.
4. 3D Görünüm'de `N` ▸ **Mekanik Parça** sekmesini açın veya `Shift+A` ▸ **Mesh** menüsünü kullanın.

## Hızlı kullanım

1. `Shift+A` ▸ **Mesh ▸ Mekanik Parça** yolundan parça türünü seçin veya panelden oluşturun.
2. Diş sayısı, modül, kalınlık, çap gibi parametreleri mm cinsinden girin.
3. Oluşturulan nesne sahneye metre ölçeğinde eklenir.
4. Malzeme ve görünüm ayarlarını panelden uygulayın.

## İpuçları

- Dişli eşleştirmelerinde aynı modül ve uygun diş sayısı oranını kullanın.
- Vida/cıvata ölçülerini gerçek standartlara yakın seçmek, montaj görsellerinde ölçek tutarlılığı sağlar.
- Yüksek diş sayısı ve ince modül, ağır mesh oluşturabilir; görselleştirme için gerekli çözünürlüğü seçin.
- Parçaları boole veya birleştirme öncesinde gerekiyorsa `Apply` ile dönüştürün.

## Dosya

- [`addons/mekanik_parca_olusturucu/mekanik_parca_olusturucu.zip`](../../addons/mekanik_parca_olusturucu/mekanik_parca_olusturucu.zip)
