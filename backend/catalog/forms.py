from django import forms

from config.forms import BootstrapFormMixin

from .models import ActiveSubstance, Drug

# значение параметра ?sort= : (поле для order_by, подпись в списке)
SORT_OPTIONS = {
    "name": ("name", "По названию"),
    "cheap": ("price", "Сначала дешёвые"),
    "expensive": ("-price", "Сначала дорогие"),
    "new": ("-created_at", "Сначала новые"),
}


class DrugFilterForm(BootstrapFormMixin, forms.Form):
    """Параметры каталога из адреса: поиск, форма выпуска, вещество, сортировка."""

    q = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={"placeholder": "Поиск по названию и веществу"}),
    )
    release_form = forms.ChoiceField(
        required=False, choices=[("", "Любая форма выпуска"), *Drug.ReleaseForm.choices]
    )
    substance = forms.ModelChoiceField(
        queryset=ActiveSubstance.objects.all(),
        required=False,
        to_field_name="slug",
        empty_label="Любое вещество",
    )
    sort = forms.ChoiceField(
        required=False, choices=[(key, option[1]) for key, option in SORT_OPTIONS.items()]
    )
