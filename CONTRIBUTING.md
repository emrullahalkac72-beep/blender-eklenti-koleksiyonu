# Katkı Rehberi

Bu depoya katkı sağladığınız için teşekkürler. Aşağıdaki kurallar, değişikliklerin tutarlı ve
test edilebilir kalmasına yardımcı olur.

## Hata bildirimi

Issue açmadan önce:

1. Aynı sorunun daha önce bildirilip bildirilmediğini kontrol edin.
2. Blender sürümünüzü, işletim sisteminizi ve eklenti sürümünü not edin.
3. `Window ▸ Toggle System Console` çıktısındaki hatayı ekleyin.
4. Mümkünse sorunu yeniden üreten en küçük adımları yazın.

## Özellik isteği

- Hangi eklentiyle ilgili olduğunu belirtin.
- Kullanım senaryosunu ve beklenen davranışı açıklayın.
- Varsa alternatif çözümleri paylaşın.

## Geliştirme akışı

1. Depoyu forklayın.
2. Anlamlı bir dal adı oluşturun: `fix/mimar-doseme-hatasi`, `feat/tesisat-metraj-filtresi`.
3. Değişikliklerinizi yapın.
4. Blender'da test edin.
5. Açıklayıcı bir commit mesajı yazın.
6. Pull request açın.

## Kod kuralları

- Eklenti meta verileri `bl_info` (klasik eklenti) veya `blender_manifest.toml` (Extension) içinde tutulur.
- Kullanıcıya görünen etiketler Türkçe olmalıdır; iç değişken adları İngilizce olabilir.
- Her yeni operatör ve panel için `bl_idname` benzersiz olmalıdır.
- Kayıt (`register`) ve kaldırma (`unregister`) işlemleri simetrik olmalıdır.
- Dosya yollarını sabit kodlamayın; `bpy.path.abspath` ve kullanıcı tercihlerini kullanın.
- Harici bağımlılık eklemeyin; eklentiler Blender'ın kendi Python ortamında çalışmalıdır.
- Kullanıcı verilerini (sahne, materyal, preset) izinsiz değiştiren işlemlerde onay isteyin.

## Test

Pull request öncesinde en az şu sürümlerde deneyin:

| Eklenti türü | Test sürümü |
|--------------|-------------|
| Klasik `.py` eklentiler | Blender 4.2+ ve mümkünse minimum sürüm |
| Extension | Blender 4.2+ |
| QuickMaterial Pro | Blender 4.5 LTS |

Depodaki otomatik kontroller:

```bash
python tools/check_links.py             # Markdown bağlantıları
python tools/package_addons.py --check  # Eklenti meta verileri ve ZIP yapısı
```

Testte şunları kontrol edin:

- Eklenti hatasız etkinleşiyor ve devre dışı bırakılıyor.
- Paneller doğru sekmede görünüyor.
- Yeni işlem geri alınabiliyor (`Ctrl+Z`).
- Kaydetme / yeniden açma sonrası veriler korunuyor.
- Konsolda hata veya uyarı oluşmuyor.

## Pull request

PR açıklamasında şunlar bulunmalıdır:

- Ne değişti ve neden?
- Hangi eklenti(ler) etkilendi?
- Nasıl test edildi?
- Varsa ekran görüntüsü veya kısa video.

## Lisans

Katkılarınız GPL-3.0-or-later lisansı altında kabul edilir.
