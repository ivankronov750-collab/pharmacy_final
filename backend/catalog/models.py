from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse

from .signals import stock_replenished


class Category(models.Model):
    name = models.CharField("Название", max_length=100, unique=True)
    slug = models.SlugField("Адрес (slug)", max_length=100, unique=True)
    description = models.TextField("Описание", blank=True)

    class Meta:
        verbose_name = "категория"
        verbose_name_plural = "категории"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("catalog:drug_list_by_category", args=[self.slug])


class ActiveSubstance(models.Model):
    name = models.CharField("Название", max_length=150, unique=True)
    slug = models.SlugField("Адрес (slug)", max_length=150, unique=True)

    class Meta:
        verbose_name = "действующее вещество"
        verbose_name_plural = "действующие вещества"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Drug(models.Model):
    class ReleaseForm(models.TextChoices):
        TABLETS = "tablets", "Таблетки"
        CAPSULES = "capsules", "Капсулы"
        SYRUP = "syrup", "Сироп"
        DROPS = "drops", "Капли"
        OINTMENT = "ointment", "Мазь"
        SPRAY = "spray", "Спрей"
        POWDER = "powder", "Порошок"
        SOLUTION = "solution", "Раствор"

    category = models.ForeignKey(
        Category, verbose_name="Категория", on_delete=models.PROTECT, related_name="drugs"
    )
    substance = models.ForeignKey(
        ActiveSubstance,
        verbose_name="Действующее вещество",
        on_delete=models.PROTECT,
        related_name="drugs",
    )
    name = models.CharField("Название", max_length=200)
    slug = models.SlugField("Адрес (slug)", max_length=200, unique=True)
    description = models.TextField("Описание", blank=True)
    dosage = models.CharField("Дозировка", max_length=50, blank=True)
    release_form = models.CharField(
        "Форма выпуска", max_length=20, choices=ReleaseForm.choices, default=ReleaseForm.TABLETS
    )
    requires_prescription = models.BooleanField("Рецептурный", default=False)
    price = models.DecimalField(
        "Цена, ₽",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    stock = models.PositiveIntegerField("Остаток на складе", default=0)
    image = models.ImageField("Фото", upload_to="drugs/", blank=True)
    is_active = models.BooleanField("Показывать в каталоге", default=True)
    search_index = models.TextField(editable=False, blank=True)
    created_at = models.DateTimeField("Добавлен", auto_now_add=True)
    updated_at = models.DateTimeField("Изменён", auto_now=True)

    class Meta:
        verbose_name = "препарат"
        verbose_name_plural = "препараты"
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(price__gt=0), name="drug_price_positive"
            ),
        ]

    def __str__(self):
        return f"{self.name} {self.dosage}".strip()

    @classmethod
    def from_db(cls, db, field_names, values):
        drug = super().from_db(db, field_names, values)
        # Запоминаем остаток, прочитанный из БД: по нему save() заметит пополнение склада.
        drug._loaded_stock = drug.__dict__.get("stock")
        return drug

    def save(self, *args, **kwargs):
        self.search_index = f"{self.name} {self.dosage} {self.substance.name} {self.description}".lower()
        super().save(*args, **kwargs)
        was_empty = getattr(self, "_loaded_stock", None) == 0
        self._loaded_stock = self.stock
        if was_empty and self.stock > 0 and self.is_active:
            stock_replenished.send(sender=type(self), drug=self)

    def get_absolute_url(self):
        return reverse("catalog:drug_detail", args=[self.slug])

    @property
    def in_stock(self):
        return self.stock > 0
