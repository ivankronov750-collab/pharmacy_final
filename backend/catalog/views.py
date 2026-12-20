from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render

from .forms import SORT_OPTIONS, DrugFilterForm
from .models import Category, Drug

DRUGS_PER_PAGE = 8


def drug_list(request, category_slug=None):
    category = None
    drugs = Drug.objects.filter(is_active=True).select_related("category", "substance")
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        drugs = drugs.filter(category=category)

    # Неверные значения параметров (неизвестное вещество, чужая сортировка) просто игнорируются.
    filter_form = DrugFilterForm(request.GET)
    filter_form.is_valid()
    data = filter_form.cleaned_data

    if data.get("release_form"):
        drugs = drugs.filter(release_form=data["release_form"])
    if data.get("substance"):
        drugs = drugs.filter(substance=data["substance"])
    query = (data.get("q") or "").strip()
    if query:
        drugs = drugs.filter(search_index__contains=query.lower())

    sort = data.get("sort") or "name"
    drugs = drugs.order_by(SORT_OPTIONS[sort][0], "pk")

    page = Paginator(drugs, DRUGS_PER_PAGE).get_page(request.GET.get("page"))
    context = {"category": category, "page": page, "filter_form": filter_form, "query": query}
    return render(request, "catalog/drug_list.html", context)


def drug_detail(request, slug):
    drug = get_object_or_404(
        Drug.objects.select_related("category", "substance"), slug=slug, is_active=True
    )
    return render(request, "catalog/drug_detail.html", {"drug": drug})
