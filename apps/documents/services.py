from datetime import timedelta

from django.conf import settings
from django.db import connection
from django.db import transaction
from django.utils import timezone

from apps.documents.models import Document
from apps.documents.validators import sanitize_filename
from apps.documents.validators import validate_upload


class UploadRejected(Exception):
    """Kullanıcıya gösterilebilecek yükleme reddi."""


class UserDocumentBusy(UploadRejected):
    pass


class SystemBusy(UploadRejected):
    pass


STALE_MESSAGE = "İşlem yarıda kaldı, yeniden deneyin."
USER_BUSY_MESSAGE = "Şu anda başka bir belgeniz işleniyor. Lütfen bitmesini bekleyin."
SYSTEM_BUSY_MESSAGE = "Sistem şu anda başka belgelerle meşgul, kısa süre sonra yeniden deneyin."


def release_stale_processing():
    from apps.ocr.models import OCRResult

    cutoff = timezone.now() - timedelta(seconds=settings.OCR_STALE_SECONDS)
    stale_ids = list(
        Document.objects.filter(
            status=Document.Status.PROCESSING,
            updated_at__lt=cutoff,
        ).values_list("pk", flat=True)
    )
    if not stale_ids:
        return
    now = timezone.now()
    Document.objects.filter(pk__in=stale_ids).update(
        status=Document.Status.FAILED,
        updated_at=now,
    )
    for document_id in stale_ids:
        OCRResult.objects.update_or_create(
            document_id=document_id,
            defaults={
                "error_message": STALE_MESSAGE,
                "extracted_text": "",
                "content_blocks": [],
            },
        )


def _reserve_processing_slot(user):
    release_stale_processing()
    if Document.objects.filter(user=user, status=Document.Status.PROCESSING).exists():
        raise UserDocumentBusy(USER_BUSY_MESSAGE)
    processing_count = Document.objects.filter(status=Document.Status.PROCESSING).count()
    if processing_count >= settings.OCR_MAX_CONCURRENT:
        raise SystemBusy(SYSTEM_BUSY_MESSAGE)


def create_document(user, uploaded_file, title, language):
    metadata = validate_upload(uploaded_file)
    cleaned_title = (title or metadata["title"]).strip()[:200] or metadata["title"]
    original_filename = sanitize_filename(uploaded_file.name)
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(%s)", [settings.OCR_ADVISORY_LOCK_KEY])
        _reserve_processing_slot(user)
        document = Document(
            user=user,
            title=cleaned_title,
            original_filename=original_filename,
            file=uploaded_file,
            file_type=metadata["file_type"],
            language=language,
            status=Document.Status.PROCESSING,
        )
        document.save()
    from apps.ocr.services import process_document

    process_document(document)
    document.refresh_from_db()
    return document


def retry_document(document):
    if document.status != Document.Status.FAILED:
        raise UploadRejected("Yalnızca başarısız belgeler yeniden denenebilir.")
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(%s)", [settings.OCR_ADVISORY_LOCK_KEY])
        _reserve_processing_slot(document.user)
        document.status = Document.Status.PROCESSING
        document.save(update_fields=["status", "updated_at"])
    from apps.ocr.services import process_document

    process_document(document, force=True)
    document.refresh_from_db()
    return document
