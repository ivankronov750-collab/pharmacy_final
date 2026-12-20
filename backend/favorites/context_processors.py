from django.utils.functional import SimpleLazyObject

from .models import Favorite, Notification


def favorites(request):
    """Данные избранного и уведомлений для всех страниц.

    favorite_ids — номера препаратов из избранного (отметка на карточках каталога),
    unread_count — число непрочитанных уведомлений (счётчик в шапке).
    Запрос в БД выполняется, только если шаблон действительно обратится к переменной.
    """
    user = request.user
    if not user.is_authenticated:
        return {"favorite_ids": frozenset(), "unread_count": 0}
    return {
        "unread_count": SimpleLazyObject(
            lambda: Notification.objects.filter(user=user, is_read=False).count()
        ),
        "favorite_ids": SimpleLazyObject(
            lambda: set(Favorite.objects.filter(user=user).values_list("drug_id", flat=True))
        )
    }
