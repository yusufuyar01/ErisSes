# ErişSes

Her belge, herkes için erişilebilir.

ErişSes, PDF, JPG ve PNG belgelerindeki metni çıkaran ve tarayıcıda sesli okutan bir Django uygulamasıdır. Görme engelli kişiler, yaşlılar, disleksi yaşayanlar ve dijital belge okumakta zorlanan herkes için tasarlanmıştır. Hedef, WCAG 2.2 AA düzeyidir.

## English summary

ErişSes extracts text from PDF, JPG, and PNG files and reads it aloud in the browser with the Web Speech API. Text-based PDF pages are read directly. Scanned pages and images go through Tesseract. The interface is server-rendered with Django templates and Bootstrap 5. Preferences such as font size, spacing, contrast, and theme are stored for each account.

## Gereksinimler

- Python 3.12
- PostgreSQL 16
- Tesseract 5, `tur` ve `eng` dil verileri
- Windows’ta Tesseract yolu, örneğin `C:\Program Files\Tesseract-OCR\tesseract.exe`

## Kurulum

```bash
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env
```

`.env` içinde `SECRET_KEY` ve veritabanı şifresini doldurun. `DEBUG` geliştirmede `True` olabilir. Yayın ortamında `False` olmalıdır.

PostgreSQL için Docker:

```bash
docker compose up -d
```

Docker kullanmıyorsanız PostgreSQL 16’yı yerelde kurun ve `.env` değerlerini ona göre yazın. Veritabanı adı `erisses` olabilir.

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Windows’ta Tesseract PATH’te değilse `.env` içine şunu ekleyin:

```text
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

Linux örneği:

```bash
sudo apt-get install tesseract-ocr tesseract-ocr-tur tesseract-ocr-eng
```

## Sınırlar

- Dosya en fazla 10 MB
- PDF en fazla 20 sayfa
- Aynı anda en fazla 1 OCR işi
- Kullanıcı başına 1 işlenmekte olan belge
- Görsel açılışı 20 milyon pikselde reddedilir
- OCR’a giden görüntü 8 milyon pikseli ve 3000 px uzun kenarı aşmaz
- Parola korumalı PDF desteklenmez
- Ses, tarayıcının Web Speech API’si ile üretilir. Ücretli bir TTS servisi yoktur

Gunicorn önerisi: `gunicorn config.wsgi --workers 2 --timeout 120`. Worker sayısı 2, OCR kotası 1’dir. Bir worker belge işlerken diğeri sayfa isteklerini karşılar.

## Test

```bash
python manage.py test
python manage.py test tests.e2e
```

İkinci komut Playwright ve `tests/e2e/vendor/axe.min.js` ister. Playwright tarayıcıları: `python -m playwright install chromium`.

Elle erişilebilirlik listesi: [tests/manual/wcag-2.2-aa.md](tests/manual/wcag-2.2-aa.md). Bu liste CI’da çalışmaz.

Yayın denetimi, `DEBUG=False` ve üretim ortam değişkenleriyle:

```bash
python manage.py check --deploy
```

## Yayın

- `DEBUG=False`, güçlü `SECRET_KEY`, gerçek `ALLOWED_HOSTS`
- `python manage.py collectstatic`
- WhiteNoise statik dosyaları sunar
- `gunicorn config.wsgi --workers 2 --timeout 120`
- PostgreSQL ve medya dizini kalıcı diskte durmalıdır. Geçici diskteki belgeler kaybolur
- HTTPS çerezleri ve HSTS, `DEBUG=False` iken açılır
- Şifre sıfırlama için konsol e-posta backend’i üretimde bırakılmamalıdır

Belgeler herkese açık bir medya adresinden sunulmaz. İndirme, belge sahibinin oturumuyla Django üzerinden yapılır.

## Mimari

- `accounts`: özel kullanıcı, giriş, kayıt, profil
- `documents`: yükleme, doğrulama, sahip bazlı erişim, dosya temizliği
- `ocr`: sayfa bazlı PyMuPDF ve Tesseract
- `reader`: metin, düzeltme ve sesli okuma
- `accessibility`: yazı, aralık, kontrast ve tema tercihleri

OCR senkron çalışır. Celery ve Redis yoktur. `process_document()` ileride bir worker tarafından da çağrılabilir.

## Lisans

MIT. Ayrıntı için [LICENSE](LICENSE).
