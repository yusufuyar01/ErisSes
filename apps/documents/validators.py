import pymupdf
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image
from PIL.Image import DecompressionBombError


ALLOWED_EXTENSIONS = {"pdf": "pdf", "jpg": "jpg", "jpeg": "jpg", "png": "png"}
ALLOWED_CONTENT_TYPES = {
    "pdf": {"application/pdf"},
    "jpg": {"image/jpeg"},
    "png": {"image/png"},
}


def sanitize_filename(name):
    base = Path(name or "belge").name.replace("\x00", "")
    base = base.strip().replace("\\", "_").replace("/", "_")
    if not base or base in {".", ".."}:
        base = "belge"
    return base[:255]


def extension_of(filename):
    return Path(filename or "").suffix.lower().lstrip(".")


def _read_header(uploaded_file, size=16):
    position = uploaded_file.tell()
    header = uploaded_file.read(size)
    uploaded_file.seek(position)
    return header


def validate_upload(uploaded_file):
    if uploaded_file.size > settings.DOCUMENT_MAX_UPLOAD_BYTES:
        raise ValidationError("Dosya 10 MB sınırını aşıyor.")

    extension = extension_of(uploaded_file.name)
    if extension not in ALLOWED_EXTENSIONS:
        raise ValidationError("Yalnızca PDF, JPG ve PNG dosyaları yüklenebilir.")
    file_type = ALLOWED_EXTENSIONS[extension]

    content_type = getattr(uploaded_file, "content_type", "") or ""
    allowed_types = ALLOWED_CONTENT_TYPES[file_type]
    if content_type and content_type not in allowed_types:
        raise ValidationError("Dosya türü desteklenmiyor.")

    header = _read_header(uploaded_file)
    if file_type == "pdf":
        if not header.startswith(b"%PDF"):
            raise ValidationError("Dosya geçerli bir PDF değil.")
        _validate_pdf(uploaded_file)
    elif file_type == "png":
        if not header.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValidationError("Dosya geçerli bir PNG değil.")
        _validate_image(uploaded_file)
    else:
        if not header.startswith(b"\xff\xd8\xff"):
            raise ValidationError("Dosya geçerli bir JPG değil.")
        _validate_image(uploaded_file)

    original_filename = sanitize_filename(uploaded_file.name)
    title = Path(original_filename).stem[:200] or "Belge"
    return {
        "file_type": file_type,
        "original_filename": original_filename,
        "title": title,
    }


def _validate_image(uploaded_file):
    Image.MAX_IMAGE_PIXELS = settings.PILLOW_MAX_IMAGE_PIXELS
    uploaded_file.seek(0)
    try:
        with Image.open(uploaded_file) as image:
            image.load()
            if image.format not in {"JPEG", "PNG"}:
                raise ValidationError("Dosya geçerli bir görsel değil.")
            if image.width * image.height > settings.PILLOW_MAX_IMAGE_PIXELS:
                raise ValidationError("Görsel çok büyük. Daha küçük bir dosya yükleyin.")
    except DecompressionBombError as exc:
        raise ValidationError("Görsel çok büyük. Daha küçük bir dosya yükleyin.") from exc
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError("Görsel okunamadı. Geçerli bir JPG veya PNG yükleyin.") from exc
    finally:
        uploaded_file.seek(0)


def _validate_pdf(uploaded_file):
    uploaded_file.seek(0)
    data = uploaded_file.read()
    uploaded_file.seek(0)
    try:
        document = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise ValidationError(
            "Dosya okunamadı. PDF, JPG veya PNG formatında geçerli bir dosya yükleyin."
        ) from exc
    try:
        if document.is_encrypted or document.needs_pass:
            raise ValidationError("Bu PDF parola korumalı. Parolasız bir dosya yükleyin.")
        if document.page_count < 1:
            raise ValidationError("PDF sayfa içermiyor.")
        if document.page_count > settings.DOCUMENT_MAX_PDF_PAGES:
            raise ValidationError(f"PDF en fazla {settings.DOCUMENT_MAX_PDF_PAGES} sayfa olabilir.")
    finally:
        document.close()
