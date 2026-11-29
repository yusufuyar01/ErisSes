# ErişSes

Her belge, herkes için erişilebilir.

ErişSes, PDF, JPG ve PNG belgelerindeki metni çıkaran ve tarayıcıda sesli okutan bir Django uygulamasıdır. Görme engelli kişiler, yaşlılar, disleksi yaşayanlar ve dijital belge okumakta zorlanan herkes için tasarlanmıştır. Hedef, WCAG 2.2 AA düzeyidir.

Arayüz Türkçedir. Hesap, kullanıcı adı veya e-posta ile açılır. Metin katmanı olan PDF sayfaları doğrudan okunur. Taranmış sayfalar ve görseller Tesseract ile okunur. Okuma dili Türkçe veya İngilizcedir. Yazı boyutu, satır aralığı, kontrast ve tema tercihi hesaba kaydedilir.

## English summary

ErişSes extracts text from PDF, JPG, and PNG files and reads it aloud in the browser with the Web Speech API. Text-based PDF pages are read directly. Scanned pages and images go through Tesseract, in Turkish or English. The interface is Turkish, server-rendered with Django templates and Bootstrap 5. Sign-in accepts a username or an email address. Font size, spacing, contrast, and theme are stored on the account.

## Gereksinimler

- Python 3.12
- PostgreSQL 16
- Tesseract 5, Türkçe (`tur`) ve İngilizce (`eng`) dil verileriyle

Uygulama SQLite kullanmaz. `SECRET_KEY` boşsa sunucu açılmaz.

## Kurulum

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Git Bash:

```bash
py -3.12 -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env
```

`.env` içine uzun ve rastgele bir `SECRET_KEY` yazın. Geliştirmede `DEBUG=True` kalabilir.

PostgreSQL’i bu depodaki Docker Compose ile açmak için:

```bash
docker compose up -d
```

Bu dosyadaki veritabanı adı, kullanıcısı ve şifresi `erisses` olur. `.env` içinde şunlar durmalıdır:

```text
DB_NAME=erisses
DB_USER=erisses
DB_PASSWORD=erisses
DB_HOST=localhost
DB_PORT=5432
```

Docker kullanmıyorsanız PostgreSQL 16’yı yerelde kurun ve aynı dört alanı kendi veritabanınıza göre değiştirin.

```bash
python manage.py migrate
python manage.py runserver
```

Site `http://127.0.0.1:8000/` adresinde açılır. Kullanmak için kayıt olun. `/admin/` için ayrı bir yönetici hesabı isterseniz `python manage.py createsuperuser` çalıştırın.

Testler Playwright da kurar. Onu yalnızca test çalıştıracaksanız yükleyin: `pip install -r requirements-dev.txt`.

### Tesseract

Windows’ta `C:\Program Files\Tesseract-OCR\tesseract.exe` varsa uygulama yolu kendisi bulur. Başka bir yerdeyse `.env` içine yazın:

```text
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

Windows kurulumunda Türkçe dil verisi genellikle yoktur. Proje klasöründe `tessdata` dizini açın ve içine `tur.traineddata`, `eng.traineddata` ve `osd.traineddata` koyun. `tur.traineddata` durursa uygulama bu dizini kullanır. İngilizce belgeler için diğer iki dosya da aynı dizinde olmalıdır. Bu dosyalar büyük olduğu için Git’e girmez.

Linux:

```bash
sudo apt-get install tesseract-ocr tesseract-ocr-tur tesseract-ocr-eng
```

## Sınırlar

- Dosya en fazla 10 MB olabilir
- PDF en fazla 20 sayfa olabilir
- Aynı anda bir OCR işi çalışır
- Bir kullanıcının işlenmekte olan bir belgesi varken yenisi başlamaz
- 20 milyon pikseli aşan görsel yüklemede reddedilir
- OCR’a giden görüntü 8 milyon piksele ve 3000 piksel uzun kenara sığacak şekilde küçültülür
- Bir sayfa 20 saniyeyi, belgenin tamamı 90 saniyeyi aşarsa işlem durur
- Parola korumalı PDF açılmaz
- Ses, tarayıcının Web Speech API’si ile üretilir. Ücretli bir ses servisi yoktur

## Test

```bash
python manage.py test
python manage.py test tests.e2e
```

İlk komut hesap, belge, OCR, okuyucu ve erişilebilirlik testlerini çalıştırır. İkincisi Playwright ister:

```bash
python -m playwright install chromium
```

`tests/e2e/vendor/axe.min.js` depoda vardır. Elle erişilebilirlik listesi [tests/manual/wcag-2.2-aa.md](tests/manual/wcag-2.2-aa.md) dosyasındadır ve CI’da çalışmaz.

Yayın ayarlarını denetlemek için `DEBUG=False` ve üretim ortam değişkenleriyle:

```bash
python manage.py check --deploy
```

## Yayın

Bu bölüm siteyi bir sunucuya alırken gerekir.

- `DEBUG=False`, en az 50 karakterlik rastgele bir `SECRET_KEY` ve gerçek `ALLOWED_HOSTS`
- `python manage.py collectstatic`
- WhiteNoise, `DEBUG=False` iken toplanmış statik dosyaları sunar
- `gunicorn config.wsgi --workers 2 --timeout 120`
- PostgreSQL ve `media` dizini kalıcı diskte durmalıdır
- HTTPS çerezleri ve HSTS, `DEBUG=False` iken açılır
- Şifre sıfırlama e-postası üretimde gerçek bir e-posta sunucusuna bağlanmalıdır. Konsol backend’i mektubu yalnızca terminale yazar

İki Gunicorn worker önerilir çünkü aynı anda tek OCR işine izin verilir. Biri belgeyi işlerken diğeri sayfa isteklerini karşılar.

Belgeler herkese açık bir `/media/` adresinden sunulmaz. Dosyayı yalnızca belge sahibi, oturumu açıkken indirebilir.

## Mimari

- `accounts`: kullanıcı, kayıt, kullanıcı adı veya e-posta ile giriş, profil
- `documents`: yükleme, doğrulama, sahip bazlı erişim, silinen belgenin dosyasını temizleme
- `ocr`: sayfa bazlı PyMuPDF ve Tesseract
- `reader`: metin, düzeltme ve sesli okuma
- `accessibility`: yazı, aralık, kontrast ve tema tercihleri

OCR, istek sırasında senkron çalışır. Celery ve Redis yoktur. `process_document()` ileride bir worker tarafından da çağrılabilir.

## Lisans

MIT. Ayrıntı için [LICENSE](LICENSE).
