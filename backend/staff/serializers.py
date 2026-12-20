from django.utils.text import slugify
from rest_framework import serializers

from catalog.models import ActiveSubstance, Drug
from orders.serializers import OrderSerializer

CYRILLIC = dict(zip(
    "абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
    ["a", "b", "v", "g", "d", "e", "e", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r",
     "s", "t", "u", "f", "h", "c", "ch", "sh", "sch", "", "y", "", "e", "yu", "ya"],
))


def unique_slug(name):
    """Адрес препарата из названия: «Нурофен Экспресс» -> nurofen-ekspress (латиницей —
    так требует маршрут сайта drug/<slug:slug>/). При совпадении добавляется номер."""
    latin = "".join(CYRILLIC.get(char, char) for char in name.lower())
    base = slugify(latin)[:180] or "drug"
    slug, number = base, 2
    while Drug.objects.filter(slug=slug).exists():
        slug = f"{base}-{number}"
        number += 1
    return slug


class ManagerOrderSerializer(OrderSerializer):
    """Заказ в рабочем месте персонала: те же поля плюс логин покупателя."""

    customer = serializers.CharField(source="user.username", read_only=True)

    class Meta(OrderSerializer.Meta):
        fields = [*OrderSerializer.Meta.fields, "customer"]


class ManagerProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    substance_name = serializers.CharField(source="substance.name", read_only=True)
    release_form_display = serializers.CharField(source="get_release_form_display", read_only=True)

    class Meta:
        model = Drug
        fields = [
            "id",
            "name",
            "slug",
            "category",
            "category_name",
            "substance",
            "substance_name",
            "description",
            "dosage",
            "release_form",
            "release_form_display",
            "requires_prescription",
            "price",
            "stock",
            "image",
            "is_active",
            "updated_at",
        ]
        read_only_fields = ["id", "updated_at"]
        # default нужен для multipart-форм: незаполненный чекбокс в HTML-форме просто не
        # отправляется, и DRF иначе считал бы его False (препарат создавался бы скрытым).
        extra_kwargs = {
            "slug": {"required": False},
            "is_active": {"default": True},
            "requires_prescription": {"default": False},
        }

    def create(self, validated_data):
        if not validated_data.get("slug"):
            validated_data["slug"] = unique_slug(validated_data["name"])
        return super().create(validated_data)


class SubstanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActiveSubstance
        fields = ["id", "name"]
