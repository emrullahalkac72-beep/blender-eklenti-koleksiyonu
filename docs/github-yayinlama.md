# GitHub'a Yayınlama

Bu sayfa, depoyu GitHub'a taşımak ve ilk sürümü yayınlamak için izlenecek adımları içerir.

## 1. Depoyu oluşturun

### Web arayüzü ile

1. [github.com/new](https://github.com/new) sayfasını açın.
2. **Repository name** alanına `blender-eklenti-koleksiyonu` yazın.
3. **Public** seçin.
4. **Add a README file**, **Add .gitignore** ve **Choose a license** seçeneklerini **işaretlemeyin**.
5. **Create repository** düğmesine basın.

### GitHub CLI ile

GitHub CLI kurulu değilse:

```bash
winget install --id GitHub.cli
```

Ardından giriş yapıp depoyu oluşturun:

```bash
gh auth login
gh repo create blender-eklenti-koleksiyonu --public --source . --remote origin --push
```

> `gh repo create` komutu mevcut commit'leri de gönderir. Depo adı farklı olacaksa komuttaki adı değiştirin.

## 2. Yerel depoyu gönderin

GitHub CLI kullanmadıysanız:

```bash
git remote add origin https://github.com/emrullahalkac72-beep/blender-eklenti-koleksiyonu.git
git branch -M main
git push -u origin main
```

Adresin doğru olduğunu kontrol edin:

```bash
git remote -v
```

## 3. Depo ayarları

**Settings** sayfasında önerilen ayarlar:

| Ayar | Öneri |
|------|-------|
| Description | `CAD, mimarlık, tesisat, mekanik parça ve PBR malzeme üretimi için 8 Türkçe Blender eklentisi.` |
| Website | Varsa kişisel siteniz veya tanıtım sayfası |
| Issues | Açık |
| Discussions | İsteğe bağlı |
| Wiki | Kapalı |
| Projects | Kapalı |
| Social preview | `docs/gorseller/kapak.svg` dosyasını PNG'ye çevirip yükleyin (1280 × 640 önerilir) |

**Topics** alanına şu etiketleri ekleyebilirsiniz:

```text
blender blender-addon blender-extension blender3d cad architecture bim mep pbr material procedural turkish 3d-modeling
```

## 4. İlk sürümü yayınlayın

### Paketleri üretin

```bash
python tools/package_addons.py
```

Bu komut `dist/` klasöründe şunları oluşturur:

```text
dist/
├── cad_precision-1.5.0.py
├── mimar_atolyesi-1.0.0.py
├── tesisat_pro-1.0.0.py
├── pbr_master-1.3.0.py
├── hizala_pro-1.2.1.zip
├── mekanik_parca_olusturucu-1.1.0.zip
├── pbr_asset_studio-1.0.0.zip
├── quickmaterial_pro-1.2.0.zip
└── SHA256SUMS.txt
```

### GitHub CLI ile

```bash
gh release create v1.0.0 dist/* \
  --title "v1.0.0 - İlk sürüm" \
  --notes "8 Blender eklentisi tek depoda. Kurulum ve ayrıntılar için README'ye bakın."
```

### Web arayüzü ile

1. Depoda **Releases ▸ Draft a new release** yolunu izleyin.
2. **Choose a tag** alanına `v1.0.0` yazıp yeni etiket oluşturun.
3. Başlık: `v1.0.0 - İlk sürüm`.
4. Açıklamaya [CHANGELOG.md](../CHANGELOG.md) içeriğini veya kısa bir özet ekleyin.
5. `dist/` içindeki tüm dosyaları (özellikle `SHA256SUMS.txt`) ekleyin.
6. **Publish release** düğmesine basın.

## 5. Yayın sonrası kontrol

- [ ] GitHub Actions **Validate** işi yeşil.
- [ ] README'de kapak görseli ve tüm bağlantılar görünüyor.
- [ ] Depo açıklaması ve topics dolu.
- [ ] Release altında 8 paket + `SHA256SUMS.txt` var.
- [ ] Paketlerden biri indirilip Blender'da kurularak test edildi.
- [ ] `main` dalı korumalı (Settings ▸ Branches) — isteğe bağlı.

## 6. Güncelleme akışı

Yeni sürümde:

1. Eklentinin `bl_info` veya `blender_manifest.toml` sürümünü artırın.
2. [CHANGELOG.md](../CHANGELOG.md) dosyasına yeni başlığı ekleyin.
3. Doğrulama ve paketleme komutlarını çalıştırın:

   ```bash
   python tools/check_links.py
   python tools/package_addons.py --check
   python tools/package_addons.py
   ```

4. Değişiklikleri commit'leyip gönderin.
5. Yeni etiketle release oluşturun:

   ```bash
   git tag v1.1.0
   git push origin v1.1.0
   gh release create v1.1.0 dist/* --title "v1.1.0" --generate-notes
   ```

## Notlar

- `dist/` klasörü `.gitignore` içindedir; paketler yalnızca release eklentisi olarak yayınlanır.
- ZIP paketlerinin iç yapısını bozmayın: klasik eklentilerde `eklenti_adi/__init__.py`,
  Extension'da `blender_manifest.toml` bulunmalıdır.
- Kullanıcı presetleri ve sahne verileri depoya eklenmemelidir.
- Lisans metni (`LICENSE`) release paketlerine ayrıca eklenmek zorunda değildir; depo kökünde yer alır.
