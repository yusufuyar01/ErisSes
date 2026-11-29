# ErişSes manuel erişilebilirlik testi (WCAG 2.2 AA)

Bu liste otomatik çalışmaz. axe-core ve Playwright klavye tuzağını, ekran okuyucu anonsunu, %400 yeniden akışı ve Windows yüksek kontrastını kanıtlamaz. Yayın öncesi elle doldurun.

Ortam: Windows, Chrome ve bir kez Firefox, NVDA, yalnızca klavye, tarayıcı yakınlaştırması, Windows Yüksek Karşıtlık.

Sonuçlar: geçer, kalır veya yayın engeli. Yayın engeli: klavye tuzağı, etiketsiz form alanı, yüksek kontrastta görünmeyen odak, %200’de okunamayan okuyucu metni, yalnızca renkle verilen durum.

- Tarih:
- İşletim sistemi:
- Tarayıcı:
- NVDA sürümü:
- Testi yapan:

## Klavye (2.1.1, 2.1.2, 2.4.3, 2.4.7, 2.4.11)

- [ ] İlk Tab “İçeriğe geç” bağlantısındadır. Enter odağı `#icerik` hedefine taşır.
- [ ] Ana sayfa, giriş, kayıt, pano, yükleme, liste, okuyucu, ayarlar ve silme onayı fare olmadan tamamlanır.
- [ ] Odak sırası görsel sırayla uyumludur. Her sayfadan Shift+Tab ile tarayıcı çubuğuna dönülür. Tuzak yoktur.
- [ ] Odak halkası bağlantı, düğme, alan, radyo ve dosya girişinde; açık, koyu ve yüksek kontrastta görünür. Halka outline’dır.
- [ ] Okuyucuda başlat, duraklat, devam, durdur, önceki ve sonraki Enter veya Space ile çalışır.
- [ ] Escape konuşmayı durdurur ve odağı sayfadan kaçırmaz. Tek karakterli kısayol yoktur.
- [ ] Yükleme, sürükle-bırak olmadan dosya alanı ve etiketiyle yapılır.
- [ ] Silme onayında Vazgeç silmez. Onay düğmesi siler. Escape sessizce silmez.

## Ekran okuyucu, NVDA ile Chrome (1.3.1, 1.4.1, 3.3.1, 3.3.2, 4.1.2, 4.1.3)

- [ ] Ana sayfa, pano, okuyucu ve ayarlarda tek `h1` vardır, başlık düzeyi atlanmaz.
- [ ] Form alanları etiketleriyle anons edilir. Hata, `role="alert"` özetinde ve alanın adıyla duyulur.
- [ ] Belge durumu “Hazır” veya “Başarısız” sözcüğüyle duyulur.
- [ ] Okuyucuda başlık ile paragraf ayırt edilir. Sonraki paragraf odağı bloğa taşır.
- [ ] Sesin desteklenmemesi, yüklemenin işlenmesi ve kayıt mesajları canlı bölgede duyulur.
- [ ] Ayar gruplarının legend’ı vardır. Logo “ErişSes” diye duyulur. Dekoratif görseller duyulmaz.
- [ ] Düzeltme formu sayfa `fieldset` ve “Başlık” veya “Paragraf” etiketiyle dolaşılır.

## Yakınlaştırma (1.4.4, 1.4.10, 1.4.12)

- [ ] %200 yakınlaştırmada ana sayfa, giriş, liste, okuyucu ve ayarlar. Metin kesilmez, birincil eylem ulaşılır.
- [ ] %400 yakınlaştırma veya 320 CSS piksel genişlik. Okuyucu metnini veya formu tamamlamak için yatay kaydırma gerekmez.
- [ ] Yazı çok büyük, satır aralığı 2.0, harf aralığı daha geniş. Metin kırpılmaz, düğmeler görünür kalır.
- [ ] Okunan paragrafın vurgusu komşu metni kalıcı olarak örtmez.

## Yüksek kontrast (1.4.3, 1.4.11)

- [ ] Uygulama içi yüksek kontrast, açık ve koyu zeminle ayrı ayrı bakılır. Metin, düğme, form sınırı, odak halkası, durum rozeti ve bağlantı seçilir.
- [ ] Windows Yüksek Karşıtlık açıkken odak halkası, düğme sınırı ve form alanı zeminden ayrılır.
- [ ] Okunan paragraf, renk dışında sol kenarlıkla da bellidir.
- [ ] Açık, koyu, yüksek kontrast açık ve yüksek kontrast koyu kombinasyonlarında durum yalnızca renkle anlatılmaz.
- [ ] Placeholder, alanın tek adı değildir.

## Notlar
