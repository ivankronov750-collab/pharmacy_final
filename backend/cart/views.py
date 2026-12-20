from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from catalog.models import Drug

from .cart import Cart, prescription_lines
from .forms import CartAddForm


@require_POST
def cart_add(request, drug_id):
    drug = get_object_or_404(Drug, pk=drug_id, is_active=True)
    form = CartAddForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Укажите количество от 1 до 99.")
        return redirect(drug)
    cart = Cart(request)
    quantity = form.cleaned_data["quantity"]
    replace = form.cleaned_data["replace"]
    requested = quantity if replace else cart.get_quantity(drug) + quantity
    in_cart = cart.add(drug, quantity, replace=replace)
    if in_cart == 0:
        messages.error(request, f"Препарата «{drug.name}» нет в наличии.")
    elif in_cart < requested:
        messages.warning(request, f"На складе только {drug.stock} шт. препарата «{drug.name}».")
    else:
        messages.success(request, f"«{drug.name}»: в корзине {in_cart} шт.")
    return redirect("cart:detail")


@require_POST
def cart_remove(request, drug_id):
    drug = get_object_or_404(Drug, pk=drug_id)
    Cart(request).remove(drug)
    messages.info(request, f"«{drug.name}» удалён из корзины.")
    return redirect("cart:detail")


def cart_detail(request):
    lines = Cart(request).lines()
    context = {
        "lines": lines,
        "total": sum(line.total for line in lines),
        # Рецептурные препараты: для них недоступна доставка, предупреждаем уже в корзине.
        "prescription_lines": prescription_lines(lines),
    }
    return render(request, "cart/detail.html", context)
