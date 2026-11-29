from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from apps.documents.models import Document


@receiver(post_delete, sender=Document)
def delete_document_file(sender, instance, **kwargs):
    name = instance.file.name
    if not name:
        return
    storage = instance.file.storage

    def _remove_file():
        if storage.exists(name):
            storage.delete(name)

    transaction.on_commit(_remove_file)
