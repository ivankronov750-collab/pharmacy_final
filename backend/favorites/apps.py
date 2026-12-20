from django.apps import AppConfig


class FavoritesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "favorites"
    verbose_name = "Избранное и уведомления"

    def ready(self):
        from . import signals  # noqa: F401  (подключает обработчик сигнала)
