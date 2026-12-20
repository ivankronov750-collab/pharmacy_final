from rest_framework import serializers

from .models import Category, Drug


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug"]


class ProductSerializer(serializers.ModelSerializer):
    """Препарат (Drug) в контракте API называется product: так его ждёт React-витрина.

    Сериализатор — граница между базой и клиентом: переименовываем поля и отдаём
    только то, что витрине нужно.
    """

    title = serializers.CharField(source="name")
    category = serializers.CharField(source="category.name")
    category_slug = serializers.CharField(source="category.slug")
    substance = serializers.CharField(source="substance.name")
    release_form_display = serializers.CharField(source="get_release_form_display")

    class Meta:
        model = Drug
        fields = [
            "id",
            "title",
            "slug",
            "category",
            "category_slug",
            "substance",
            "description",
            "dosage",
            "release_form",
            "release_form_display",
            "requires_prescription",
            "price",
            "stock",
            "image",
        ]
