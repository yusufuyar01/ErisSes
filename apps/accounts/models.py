from django.contrib.auth.models import AbstractUser
from django.contrib.auth.models import UserManager as DjangoUserManager
from django.db import models
from django.db.models import Q
from django.db.models import UniqueConstraint
from django.db.models.functions import Lower


class UserManager(DjangoUserManager):
    def _require_email(self, email):
        if email is None or not str(email).strip():
            raise ValueError("E-posta adresi zorunludur.")
        return self.normalize_email(email).lower()

    def create_user(self, username, email=None, password=None, **extra_fields):
        email = self._require_email(email)
        return super().create_user(username, email, password, **extra_fields)

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        email = self._require_email(email)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    email = models.EmailField("e-posta adresi", unique=True)

    objects = UserManager()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=~Q(email=""),
                name="accounts_user_email_not_blank",
                violation_error_message="E-posta adresi zorunludur.",
            ),
            UniqueConstraint(
                Lower("email"),
                name="accounts_user_email_ci_unique",
                violation_error_message="Bu e-posta adresi zaten kayıtlı.",
            ),
        ]

    def save(self, *args, **kwargs):
        if self.email:
            self.email = type(self).objects.normalize_email(self.email).lower()
        super().save(*args, **kwargs)
