# Anıl Telekomünikasyon – Kurumsal Tanıtım Filmi

Kodla üretilen, **Türkçe seslendirmeli** tanıtım filmi: 1920×1080, 30 fps, H.264 (CRF 18) + AAC 192k.

**Akış:** Giriş (logo, slogan) → 9 marka (Dahua, Ajax Systems, Ruijie, Lande, Paradox, Karel, Yealink, Gigaset, Seagate, Toshiba, Western Digital; her biri marka tanıtımı + ürün kategorisi slaytları) → mağaza dış cephe → iletişim (telefon · web · adres · e-posta).

## Gerçekçilik ilkeleri (kodda uygulanır)
- **Yalnızca gerçek görsel:** logo ve ürün fotoğrafları `assets/` altından gelir. Yapay zekâ ile ürün/logo üretilmez, **yer tutucu çizilmez**. Görseli olmayan ürünün slaytı atlanır, logosu olmayan markada marka adı yazı olarak gösterilir; her ikisi de uyarı olarak raporlanır.
- **Sinematik hareket:** her fotoğrafta yavaş Ken Burns (komşu sahnelerde farklı yön); mağaza karesinde yavaş yaklaşan kamera. Titreme olmaması için kaynak 4K'ya ölçeklenip öyle işlenir.
- **Stüdyo hissi:** ürünlerin arka planı temizlenir, yumuşak gölge + hafif yansıma eklenir; çok hafif vignette ve renk düzeltmesi.
- **Geçişler:** yumuşak çapraz geçiş ve hafif kayma (`config.json > video.transitions`). Spin/3D yok.
- **Yazılar:** logo ve metinler keskin, sade (fade + hafif yukarı kayma).
- **Çözünürlük uyarısı:** düşük çözünürlüklü fotoğraf (ürün < 700 px, mağaza < 1920 px) için uyarı verilir.
- **Senkron:** her slaytın süresi seslendirmeden otomatik hesaplanır; slayt, konuşma bitmeden değişmez; geçişler cümle başlarına hizalanır.

## Ses
- **Sağlayıcı önceliği:** ElevenLabs (`eleven_multilingual_v2`, stability 0.40, style 0.35, doğal hız) → Google Cloud TTS (Chirp3-HD, yoksa Wavenet) → Edge TTS (yedek, anahtarsız). Yalnızca anahtarı tanımlı olanlar denenir; biri çalışmazsa sıradakine geçilir, hiçbiri çalışmazsa sessiz video üretmek yerine açık hata verilir.
- **Metinler** günlük konuşma dilinde: kısa cümleler, "Peki hangi markalarla çalışıyoruz?" gibi doğal bağlaçlar, virgül ve üç noktayla nefes payı.
- **Telaffuz sözlüğü:** `pronunciation.json` (`"Seagate": "sigeyt"`). Yanlış okunan her kelimeyi buraya ekleyin; ekrandaki yazı değişmez.
- **Normalizasyon:** seslendirme −16 LUFS'a normalize edilir; `config.json > audio > room_reverb: true` hafif oda sesi ekler.
- **Müzik:** `assets/music.mp3` (bu projede **sentezlenmiş, özgün, telifsiz** bir pad; `make music` ile yeniden üretilir). Konuşma sırasında otomatik kısılır (ducking). Kendi müziğinizle değiştirebilirsiniz.

## GitHub'da MP4 olarak indirme (adım adım)
1. **Depo:** github.com → **+ → New repository** → `anil-telekom-video` → **Create repository**.
2. **Dosyalar:** **uploading an existing file** → zip'i açıp içindekilerin **tamamını** (`src`, `templates`, `assets`, `content.json`, `config.json`, `pronunciation.json`, `requirements.txt`, `Makefile`, `README.md`, `.gitignore`…) sürükleyin → **Commit changes**.
3. **İş akışı:** `.github` klasörü gizli olduğu için elle ekleyin: **Add file → Create new file** → ad kutusuna `.github/workflows/build-video.yml` yazın → zip'teki aynı dosyanın içeriğini yapıştırın → **Commit changes**.
4. **Ses anahtarı (önerilir):** **Settings → Secrets and variables → Actions → New repository secret**: `ELEVENLABS_API_KEY` + `ELEVENLABS_VOICE_ID` (Voice Library'den Türkçe konuşan kadın bir ses seçin) veya `GOOGLE_TTS_API_KEY`. Hiçbiri yoksa Edge TTS kullanılır.
5. **Üretim:** **Actions → Videoyu üret → Run workflow**. Süre: marka görsellerine bağlı olarak ~15–30 dk. (Sonradan `content.json`, `assets/` vb. değiştirip commit ederseniz video kendiliğinden yeniden üretilir.)
6. **Görsel raporu:** çalışma bitince sayfanın üstündeki **Summary** bölümünde hangi logo/ürün görselinin indirildiği, hangilerinin **EKSİK** olduğu tablo olarak görünür.
7. **MP4'ü indirin:**
   - **Releases** (en kolayı): depo ana sayfası, sağ kenar → **Releases** → en üstteki sürüm → **Assets** → `anil-telekom-tanitim.mp4`.
   - veya **Actions → son çalışma → Artifacts → `anil-telekom-tanitim`** (zip iner, içinde MP4).

> "Resource not accessible by integration" hatası: **Settings → Actions → General → Workflow permissions → Read and write permissions** → Save, sonra tekrar çalıştırın.

## Görseller: otomatik + elle
`make assets` (GitHub'da otomatik çalışır) resmî sitelerden logo ve ürün görseli bulmaya çalışır: önce elle koyduğunuz dosyalar, sonra `content.json` içindeki `logo_url` / `image_url`, sonra marka sayfası (`url`) ve ürün sayfasından (`page`) otomatik keşif. Banner, yanlış oran ve çok küçük görseller elenir.

Otomatik bulunamayanlar için **gerçek** fotoğrafı doğrudan depoya koyun (GitHub'da **Add file → Upload files**):
- Logolar: `assets/brands/<marka>.png` (şeffaf PNG tercih edilir; örn. `dahua.png`, `ajax.png`, `ruijie.png`, `lande.png`, `paradox.png`, `gigaset.png`, `karel.png`, `seagate.png`, `yealink.png`)
- Ürünler: `assets/products/<ad>.jpg|png` (dosya adları `content.json > brands[].products[].image` alanındadır). En az 1500 px, temiz (beyaz/şeffaf) fonlu stüdyo fotoğrafı önerilir.
- Mağaza: `assets/office.jpg` (≥ 1920 px) veya kısa bir klip için `content.json > office.video`.

Marka/ürün görselleri ilgili markaların telif ve marka hakkı kapsamındadır; yetkili bayi olarak kullanım izninizi ve markaların kurumsal kimlik kurallarını kontrol edin.

## Ürün fotoğraflarını ve logoları değiştirme

Her ürün kategorisi **birden fazla ürünü yan yana** gösterir: kategori başına 3 fotoğraf yuvası vardır (`...-1`, `...-2`, `...-3`). Dolu olan yuvalar sahnede aynı zemin çizgisinde dizilir; boş yuvalar sessizce atlanır. Hiç fotoğrafı olmayan kategorinin slaytı atlanır (sahte görsel üretilmez).
Yuva sayısını artırmak için (en çok 4) `content.json` içinde ilgili kategorinin `images` listesine yeni bir satır ekleyin.

**Kural:** dosya, aşağıdaki tablodaki adla `assets/products/` (logolar için `assets/brands/`) klasörüne konur. Aynı adlı dosya varsa üzerine yazılır. Uzantı fark etmez (`.jpg`, `.jpeg`, `.png`, `.webp` aynı ad için kabul edilir).

**GitHub web arayüzünde:**
1. Depoda `assets/products` klasörüne girin.
2. Eski dosya varsa tıklayıp sağ üstteki çöp kutusuyla silin ve **Commit changes** deyin (üzerine yüklemek de yeterlidir).
3. **Add file → Upload files** ile yeni fotoğrafları sürükleyin; adlar tablodakilerle birebir aynı olmalı.
4. **Commit changes**. `assets/` değiştiği için video kendiliğinden yeniden üretilir; elle başlatmak için **Actions → Videoyu üret → Run workflow**.

**Codespaces / kendi bilgisayarınızda:** dosyaları Gezgin'de `assets/products` klasörüne sürükleyin, sonra `git add -A && git commit -m "ürün görselleri" && git push`.

**İyi sonuç için:** ürün tek başına, mümkünse düz (beyaz/açık gri) zeminde, en az 1500 px olsun. Hazır **şeffaf PNG** en temiz sonucu verir.

| Marka | Kategori | Fotoğraf dosyaları (en az 1, en çok 3 dolu yuva) |
|---|---|---|
| Dahua | IP Kameralar | `dahua-kamera-1.jpg`, `dahua-kamera-2.jpg`, `dahua-kamera-3.jpg` |
|  | NVR Kayıt Cihazları | `dahua-nvr-1.jpg`, `dahua-nvr-2.jpg`, `dahua-nvr-3.jpg` |
|  | Switch'ler | `dahua-switch-1.jpg`, `dahua-switch-2.jpg`, `dahua-switch-3.jpg` |
|  | Kablolar | `dahua-kablo-1.jpg`, `dahua-kablo-2.jpg`, `dahua-kablo-3.jpg` |
| Ajax Systems | Hub'lar | `ajax-hub-1.jpg`, `ajax-hub-2.jpg`, `ajax-hub-3.jpg` |
|  | Sirenler | `ajax-siren-1.jpg`, `ajax-siren-2.jpg`, `ajax-siren-3.jpg` |
|  | Manyetik Kontaklar | `ajax-kontak-1.jpg`, `ajax-kontak-2.jpg`, `ajax-kontak-3.jpg` |
|  | PIR Hareket Dedektörleri | `ajax-pir-1.jpg`, `ajax-pir-2.jpg`, `ajax-pir-3.jpg` |
|  | ReX Menzil Genişletici | `ajax-rex-1.jpg`, `ajax-rex-2.jpg`, `ajax-rex-3.jpg` |
| Ruijie Networks | Switch'ler | `ruijie-switch-1.jpg`, `ruijie-switch-2.jpg`, `ruijie-switch-3.jpg` |
|  | Access Point'ler | `ruijie-ap-1.jpg`, `ruijie-ap-2.jpg`, `ruijie-ap-3.jpg` |
| Lande | Rack Kabinler | `lande-kabin-1.jpg`, `lande-kabin-2.jpg`, `lande-kabin-3.jpg` |
| Paradox | Sirenler | `paradox-siren-1.jpg`, `paradox-siren-2.jpg`, `paradox-siren-3.jpg` |
|  | PIR Dedektörler | `paradox-pir-1.jpg`, `paradox-pir-2.jpg`, `paradox-pir-3.jpg` |
|  | Manyetik Kontaklar | `paradox-kontak-1.jpg`, `paradox-kontak-2.jpg`, `paradox-kontak-3.jpg` |
| Karel | IP Telefonlar | `karel-ip-1.jpg`, `karel-ip-2.jpg`, `karel-ip-3.jpg` |
|  | Santraller | `karel-santral-1.jpg`, `karel-santral-2.jpg`, `karel-santral-3.jpg` |
|  | Analog Telefonlar | `karel-analog-1.jpg`, `karel-analog-2.jpg`, `karel-analog-3.jpg` |
| Yealink | Telefonlar | `yealink-telefon-1.jpg`, `yealink-telefon-2.jpg`, `yealink-telefon-3.jpg` |
| Gigaset | Masaüstü Telefonlar | `gigaset-masaustu-1.jpg`, `gigaset-masaustu-2.jpg`, `gigaset-masaustu-3.jpg` |
|  | Kablosuz Telefonlar | `gigaset-kablosuz-1.jpg`, `gigaset-kablosuz-2.jpg`, `gigaset-kablosuz-3.jpg` |
| Seagate | Hard Diskler | `seagate-disk-1.jpg`, `seagate-disk-2.jpg`, `seagate-disk-3.jpg` |
| Toshiba | Hard Diskler | `toshiba-disk-1.jpg`, `toshiba-disk-2.jpg`, `toshiba-disk-3.jpg` |
| Western Digital | Hard Diskler | `wd-disk-1.jpg`, `wd-disk-2.jpg`, `wd-disk-3.jpg` |

**Logolar** (`assets/brands/`):
- Dahua: `assets/brands/dahua.png`
- Ajax Systems: `assets/brands/ajax.png`
- Ruijie Networks: `assets/brands/ruijie.png`
- Lande: `assets/brands/lande.png`
- Paradox: `assets/brands/paradox.png`
- Karel: `assets/brands/karel.png`
- Yealink: `assets/brands/yealink.png`
- Gigaset: `assets/brands/gigaset.png`
- Seagate: `assets/brands/seagate.png`
- Toshiba: `assets/brands/toshiba.png`
- Western Digital: `assets/brands/western-digital.png`

## Logo ve ürün işleme (otomatik)
- **Logolar:** düz arka planı silinir, boşlukları kırpılır ve hepsi aynı tuvale **eşit görsel alanla** yerleştirilir; geniş yazı logosu da kare amblem de aynı ağırlıkta görünür. Çok açık renkli (beyaz) logolar otomatik koyu zemine alınır.
- **Ürünler:** arka plan `rembg` ile (yapay zekâ yalnızca nesneyi ayırır, görseli değiştirmez/üretmez) silinir, gölge ve leke kalıntıları ile küçük delikler temizlenir, kenardaki beyaz halka giderilir. rembg çalışmazsa kenar rengine dayalı klasik yönteme geçilir. Ayar: `config.json > cutout > engine` (`auto` | `rembg` | `classic` | `none`).
- Sonuçlar `cache/cutouts` ve `cache/logos` altında saklanır; dosyayı değiştirirseniz otomatik yeniden hesaplanır.

## Metinleri değiştirme
Her şey `content.json` içindedir: ekran yazıları ve **seste okunan** `narration` alanları. Telefon, web ve e-posta okunuşları `contact.narration` içinde elle yazılıdır; bilgiyi değiştirirseniz onu da güncelleyin. Bir markayı çıkarmak için `brands` listesinden silin.

## Kendi bilgisayarınızda
```bash
make setup     # paketler + Chromium (bir kez); FFmpeg kurulu olmalı
make assets    # logo/ürün görsellerini indir + rapor (cache/asset-report.md)
make audio     # yalnızca seslendirmeleri üret, süreleri göster
make video     # output/anil-telekom-tanitim.mp4
```
Ses anahtarlarını `.env.example` dosyasını `.env` olarak kopyalayıp doldurun.

## Sorun giderme
- **"Hiçbir seslendirme sağlayıcısı çalışmadı":** Edge TTS GitHub sunucularında engellenmiş olabilir; ElevenLabs veya Google anahtarı ekleyin.
- **Çok sayıda "EKSİK / ATLANDI" uyarısı:** ilgili görselleri yukarıdaki yollara elle koyun.
- **Telaffuz hatası:** `pronunciation.json`'a ekleyin; `make audio` ile sadece sesleri yeniden üretip dinleyin (önbellek sayesinde değişmeyen metinler yeniden üretilmez).
