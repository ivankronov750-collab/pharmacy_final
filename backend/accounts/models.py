from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Пользователь аптеки: покупатель, менеджер или администратор."""

    phone = models.CharField("Телефон", max_length=30, blank=True)
