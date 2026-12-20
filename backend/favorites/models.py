from django.conf import settings
from django.db import models

from catalog.models import Drug


class Favorite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Пользователь",
        on_delete=models.CASCADE,
        related_name="favorites",
    )
    drug = models.ForeignKey(
        Drug, verbose_name="Препарат", on_delete=models.CASCADE, related_name="favorited_by"
    )
    created_at = models.DateTimeField("Добавлено", auto_now_add=True)

    class Meta:
        verbose_name = "избранное"
        verbose_name_plural = "избранное"
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(fields=["user", "drug"], name="favorite_unique_user_drug"),
        ]

    def __str__(self):
        return f"{self.user} → {self.drug}"


class Notification(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Пользователь",
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    drug = models.ForeignKey(
        Drug,
        verbose_name="Препарат",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )
    text = models.CharField("Текст", max_length=255)
    link = models.CharField("Ссылка", max_length=255, blank=True)
    created_at = models.DateTimeField("Дата", auto_now_add=True)
    is_read = models.BooleanField("Прочитано", default=False)

    class Meta:
        verbose_name = "уведомление"
        verbose_name_plural = "уведомления"
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return self.text
