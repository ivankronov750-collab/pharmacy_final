from rest_framework.permissions import BasePermission

MANAGERS_GROUP = "Менеджеры"


def is_manager(user):
    """Персонал: администратор или участник группы «Менеджеры»."""
    return bool(
        user
        and user.is_authenticated
        and (user.is_superuser or user.groups.filter(name=MANAGERS_GROUP).exists())
    )


class IsManager(BasePermission):
    """Доступ к рабочему месту персонала. Остальным: аноним — 401, покупатель — 403."""

    message = "Раздел доступен только сотрудникам аптеки."

    def has_permission(self, request, view):
        return is_manager(request.user)
