from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    # В API препарат называется product (как в каталоге); у старых уведомлений его может не быть.
    product_id = serializers.IntegerField(source="drug_id", read_only=True, allow_null=True)

    class Meta:
        model = Notification
        fields = ["id", "text", "product_id", "created_at", "is_read"]
        read_only_fields = fields
