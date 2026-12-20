from django import forms

from config.forms import BootstrapFormMixin

from .models import Order, PickupPoint


class OrderForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Order
        fields = ["delivery_method", "pickup_point", "full_name", "phone", "address", "comment"]
        widgets = {
            "phone": forms.TextInput(attrs={"placeholder": "+7 ..."}),
            "comment": forms.Textarea(attrs={"rows": 3}),
        }
        help_texts = {
            "pickup_point": "Нужен только для самовывоза",
            "address": "Нужен только для доставки",
        }

    def __init__(self, *args, pickup_only=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["pickup_point"].queryset = PickupPoint.objects.filter(is_active=True)
        self.fields["pickup_point"].empty_label = "— не выбран —"
        if pickup_only:
            # В корзине есть рецептурный препарат: доставка недоступна.
            pickup = Order.DeliveryMethod.PICKUP
            method = self.fields["delivery_method"]
            method.choices = [(pickup.value, pickup.label)]
            method.initial = pickup.value
            method.error_messages["invalid_choice"] = (
                "Для рецептурных препаратов доступен только самовывоз."
            )

    def clean(self):
        cleaned = super().clean()
        method = cleaned.get("delivery_method")
        if method == Order.DeliveryMethod.DELIVERY:
            if not cleaned.get("address"):
                self.add_error("address", "Укажите адрес доставки.")
            cleaned["pickup_point"] = None
        elif method == Order.DeliveryMethod.PICKUP:
            if not cleaned.get("pickup_point"):
                self.add_error("pickup_point", "Выберите пункт выдачи.")
            cleaned["address"] = ""
        return cleaned
