from django.dispatch import receiver

from catalog.signals import stock_replenished

from .models import Favorite, Notification


@receiver(stock_replenished)
def notify_about_restock(sender, drug, **kwargs):
    """Остаток препарата вырос с 0: уведомляем всех, у кого он в избранном."""
    user_ids = Favorite.objects.filter(drug=drug).values_list("user_id", flat=True)
    Notification.objects.bulk_create(
        [
            Notification(
                user_id=user_id,
                drug=drug,
                text=f"Препарат снова в наличии: {drug}",
                link=drug.get_absolute_url(),
            )
            for user_id in user_ids
        ]
    )
