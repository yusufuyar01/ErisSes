"""Sayfa bazlı metin çıkarma.

PDF sayfalarında önce metin katmanına bakılır. Anlamlı metin varsa PyMuPDF
kullanılır. Aksi halde sayfa görüntülenir ve Tesseract çalışır. OCR, çağıranın
veritabanı transaction'ının dışında çalışmalıdır.
"""

import logging
import math
import time

import pymupdf
from django.conf import settings
from PIL import Image
from PIL.Image import DecompressionBombError

from apps.documents.models import Document
from apps.ocr.models import OCRResult

logger = logging.getLogger("apps.ocr")

LANGUAGE_TO_TESSERACT = {"tr": "tur", "en": "eng"}
MAX_TEXT_LENGTH = 200_000

MESSAGE_UNREADABLE = "Dosya okunamadı. PDF, JPG veya PNG formatında geçerli bir dosya yükleyin."
MESSAGE_PASSWORD = "Bu PDF parola korumalı. Parolasız bir dosya yükleyin."
MESSAGE_TOO_LONG = "Belge çok uzun sürdü. Daha kısa bir dosya deneyin."
MESSAGE_SERVICE = "Metin tanıma hizmeti kullanılamıyor."
MESSAGE_GENERIC = "Belge işlenirken bir sorun oluştu. Lütfen yeniden deneyin."
MESSAGE_EMPTY = "Belgede okunabilir metin bulunamadı."
MESSAGE_PAGE_LIMIT = "PDF sayfa sınırı aşıldı."


class UserFacingOcrError(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.user_message = message


def fit_scale(width, height, max_pixels, max_edge):
    """Görüntüyü piksel ve uzun kenar tavanına sığdıran ölçek."""
    if width <= 0 or height <= 0:
        return 1.0
    scale = 1.0
    longest = max(width, height)
    if longest > max_edge:
        scale = min(scale, max_edge / longest)
    pixels = width * height * scale * scale
    if pixels > max_pixels:
        scale = min(scale, math.sqrt(max_pixels / (width * height)))
    return scale


def tesseract_language(language):
    return LANGUAGE_TO_TESSERACT.get(language, "tur")


def is_meaningful_text(text):
    compact = "".join((text or "").split())
    if not compact:
        return False
    letters = [char for char in compact if char.isalnum()]
    if len(letters) < 20:
        return False
    weird = sum(1 for char in compact if char == "\ufffd" or (ord(char) < 32 and char not in "\t"))
    if weird / len(compact) > 0.1:
        return False
    symbols = sum(1 for char in compact if not char.isalnum())
    if symbols / len(compact) > 0.5:
        return False
    return True


def downscale_for_ocr(image):
    Image.MAX_IMAGE_PIXELS = settings.PILLOW_MAX_IMAGE_PIXELS
    image = image.convert("RGB")
    scale = fit_scale(image.width, image.height, settings.OCR_MAX_IMAGE_PIXELS, settings.OCR_MAX_EDGE_PX)
    if scale < 0.999:
        width = max(1, int(image.width * scale))
        height = max(1, int(image.height * scale))
        image = image.resize((width, height), Image.Resampling.LANCZOS)
    return image


def _blocks_to_text(blocks):
    return "\n\n".join(block["text"] for block in blocks if block.get("text"))


def _average(values):
    usable = [value for value in values if value is not None]
    if not usable:
        return None
    return round(sum(usable) / len(usable), 2)


def _ocr_image(image, language, deadline):
    import pytesseract
    from pytesseract import TesseractNotFoundError

    if time.monotonic() >= deadline:
        raise UserFacingOcrError(MESSAGE_TOO_LONG)
    prepared = downscale_for_ocr(image)
    lang = tesseract_language(language)
    config = "--oem 1 --psm 3"
    timeout = settings.OCR_PAGE_TIMEOUT_SECONDS
    try:
        text = pytesseract.image_to_string(prepared, lang=lang, config=config, timeout=timeout)
        data = pytesseract.image_to_data(
            prepared,
            lang=lang,
            config=config,
            timeout=timeout,
            output_type=pytesseract.Output.DICT,
        )
    except TesseractNotFoundError as exc:
        raise UserFacingOcrError(MESSAGE_SERVICE) from exc
    except RuntimeError as exc:
        if "timeout" in str(exc).lower() or "Tesseract process timeout" in str(exc):
            raise UserFacingOcrError(MESSAGE_TOO_LONG) from exc
        logger.exception("Tesseract runtime error")
        raise UserFacingOcrError(MESSAGE_GENERIC) from exc
    except Exception as exc:
        logger.exception("Tesseract failed")
        raise UserFacingOcrError(MESSAGE_GENERIC) from exc
    confidences = []
    for raw in data.get("conf", []):
        try:
            value = float(raw)
        except (TypeError, ValueError):
            continue
        if value >= 0:
            confidences.append(value)
    confidence = _average(confidences)
    cleaned = " ".join((text or "").split())
    blocks = []
    if cleaned:
        blocks.append({"type": "paragraph", "text": cleaned, "page": 1})
    return blocks, confidence


def _heading_blocks_from_dict(page_dict, page_number):
    spans = []
    for block in page_dict.get("blocks", []):
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            pieces = []
            sizes = []
            for span in line.get("spans", []):
                piece = (span.get("text") or "").strip()
                if piece:
                    pieces.append(piece)
                    sizes.append(float(span.get("size") or 0))
            if pieces:
                spans.append({"text": " ".join(pieces), "size": max(sizes) if sizes else 0})
    if not spans:
        return []
    sizes = sorted(item["size"] for item in spans)
    body = sizes[len(sizes) // 2] or 1
    blocks = []
    for item in spans:
        kind = "paragraph"
        if item["size"] >= body * 1.2 and len(item["text"]) <= 80:
            kind = "heading"
        blocks.append({"type": kind, "text": item["text"], "page": page_number})
    return blocks


def render_zoom(width_pt, height_pt):
    base = settings.OCR_RENDER_DPI / 72
    return fit_scale(width_pt * base, height_pt * base, settings.OCR_MAX_IMAGE_PIXELS, settings.OCR_MAX_EDGE_PX)


def _render_page(page):
    zoom = render_zoom(page.rect.width, page.rect.height)
    base = settings.OCR_RENDER_DPI / 72
    matrix = pymupdf.Matrix(base * zoom, base * zoom)
    pixmap = page.get_pixmap(matrix=matrix, alpha=False)
    try:
        image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
    finally:
        pixmap = None
    return image


def extract_pdf(path, language, deadline):
    try:
        document = pymupdf.open(path)
    except Exception as exc:
        raise UserFacingOcrError(MESSAGE_UNREADABLE) from exc
    blocks = []
    confidences = []
    text_pages = 0
    ocr_pages = 0
    try:
        if document.is_encrypted or document.needs_pass:
            raise UserFacingOcrError(MESSAGE_PASSWORD)
        if document.page_count > settings.DOCUMENT_MAX_PDF_PAGES:
            raise UserFacingOcrError(MESSAGE_PAGE_LIMIT)
        for index, page in enumerate(document, start=1):
            if time.monotonic() >= deadline:
                raise UserFacingOcrError(MESSAGE_TOO_LONG)
            raw_text = page.get_text("text") or ""
            if is_meaningful_text(raw_text):
                page_blocks = _heading_blocks_from_dict(page.get_text("dict"), index)
                if not page_blocks:
                    page_blocks = [{"type": "paragraph", "text": " ".join(raw_text.split()), "page": index}]
                blocks.extend(page_blocks)
                text_pages += 1
                continue
            image = _render_page(page)
            try:
                page_blocks, confidence = _ocr_image(image, language, deadline)
            finally:
                image.close()
            for block in page_blocks:
                block["page"] = index
            blocks.extend(page_blocks)
            confidences.append(confidence)
            ocr_pages += 1
        page_count = document.page_count
    finally:
        document.close()
    return {
        "blocks": blocks,
        "page_count": page_count,
        "confidence": _average(confidences),
        "text_pages": text_pages,
        "ocr_pages": ocr_pages,
    }


def extract_image(path, language, deadline):
    Image.MAX_IMAGE_PIXELS = settings.PILLOW_MAX_IMAGE_PIXELS
    try:
        with Image.open(path) as image:
            image.load()
            blocks, confidence = _ocr_image(image, language, deadline)
    except DecompressionBombError as exc:
        raise UserFacingOcrError("Görsel çok büyük. Daha küçük bir dosya yükleyin.") from exc
    except UserFacingOcrError:
        raise
    except Exception as exc:
        raise UserFacingOcrError(MESSAGE_UNREADABLE) from exc
    return {
        "blocks": blocks,
        "page_count": 1,
        "confidence": confidence,
        "text_pages": 0,
        "ocr_pages": 1 if blocks else 0,
    }


def _summary(text_pages, ocr_pages, has_text):
    if not has_text:
        return MESSAGE_EMPTY
    parts = []
    if text_pages:
        parts.append(f"{text_pages} sayfa metin katmanından alındı")
    if ocr_pages:
        parts.append(f"{ocr_pages} sayfa OCR ile okundu")
    return ", ".join(parts) + "."


def _save_failure(document, message):
    document.status = Document.Status.FAILED
    document.save(update_fields=["status", "updated_at"])
    OCRResult.objects.update_or_create(
        document=document,
        defaults={
            "error_message": message,
            "extracted_text": "",
            "content_blocks": [],
            "processing_summary": "",
        },
    )


def _save_success(document, result):
    blocks = result["blocks"]
    text = _blocks_to_text(blocks)[:MAX_TEXT_LENGTH]
    document.status = Document.Status.COMPLETED
    document.save(update_fields=["status", "updated_at"])
    OCRResult.objects.update_or_create(
        document=document,
        defaults={
            "extracted_text": text,
            "content_blocks": blocks,
            "page_count": result["page_count"],
            "confidence": result["confidence"],
            "processing_summary": _summary(result["text_pages"], result["ocr_pages"], bool(text)),
            "error_message": "",
        },
    )


def process_document(document, force=False):
    document.refresh_from_db()
    if document.status == Document.Status.COMPLETED and not force:
        return
    document.status = Document.Status.PROCESSING
    document.save(update_fields=["status", "updated_at"])
    deadline = time.monotonic() + settings.OCR_TOTAL_TIMEOUT_SECONDS
    try:
        path = document.file.path
        if document.file_type == Document.FileType.PDF:
            result = extract_pdf(path, document.language, deadline)
        else:
            result = extract_image(path, document.language, deadline)
    except UserFacingOcrError as exc:
        logger.info("OCR failed document_id=%s reason=%s", document.pk, exc.user_message)
        _save_failure(document, exc.user_message)
        return
    except Exception:
        logger.exception("Unexpected OCR error document_id=%s", document.pk)
        _save_failure(document, MESSAGE_GENERIC)
        return
    _save_success(document, result)


def update_extracted_text(document, blocks):
    cleaned = []
    for block in blocks:
        text = " ".join(str(block.get("text", "")).split())
        if not text:
            continue
        cleaned.append(
            {
                "type": block.get("type") if block.get("type") in {"heading", "paragraph"} else "paragraph",
                "text": text,
                "page": int(block.get("page") or 1),
            }
        )
    joined = _blocks_to_text(cleaned)
    if len(joined) > MAX_TEXT_LENGTH:
        raise ValueError("Metin çok uzun.")
    result, _created = OCRResult.objects.get_or_create(document=document)
    result.extracted_text = joined
    result.content_blocks = cleaned
    result.error_message = ""
    result.save(update_fields=["extracted_text", "content_blocks", "error_message", "updated_at"])
    if document.status != Document.Status.COMPLETED:
        document.status = Document.Status.COMPLETED
        document.save(update_fields=["status", "updated_at"])
    return result
