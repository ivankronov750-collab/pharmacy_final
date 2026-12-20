from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User
from .permissions import is_manager


class UserSerializer(serializers.ModelSerializer):
    """Данные пользователя для /me/. Логин менять нельзя, остальное — профиль."""

    # Роль нужна React, чтобы показать или скрыть рабочее место персонала. Это только подсказка
    # интерфейсу: доступ к данным всё равно проверяет сервер (permissions.IsManager).
    is_manager = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "username", "email", "first_name", "last_name", "phone", "is_manager", "role",
        ]
        read_only_fields = ["id", "username"]

    def get_is_manager(self, user):
        return is_manager(user)

    def get_role(self, user):
        return "manager" if is_manager(user) else "buyer"


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["username", "email", "first_name", "last_name", "phone", "password"]

    def validate_password(self, value):
        # Те же валидаторы, что и на сайте (AUTH_PASSWORD_VALIDATORS)
        validate_password(value)
        return value

    def create(self, validated_data):
        # create_user сам хэширует пароль
        return User.objects.create_user(**validated_data)
