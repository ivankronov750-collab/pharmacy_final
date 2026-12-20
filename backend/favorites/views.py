from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from catalog.models import Drug

from .models import Favorite


def _redirect_back(request, fallback):
    """Возвращает на страницу, откуда пришёл запрос (параметр next), но только на наш сайт."""
    target = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(target)
    return redirect(fallback)


@login_required
def favorite_list(request):
    favorites = request.user.favorites.filter(drug__is_active=True).select_related(
        "drug__category", "drug__substance"
    )
    return render(request, "favorites/favorite_list.html", {"favorites": favorites})


@login_required
@require_POST
def favorite_add(request, drug_id):
    drug = get_object_or_404(Drug, pk=drug_id, is_active=True)
    _, created = Favorite.objects.get_or_create(user=request.user, drug=drug)
    if created:
        messages.success(request, f"«{drug}» добавлен в избранное.")
    else:
        messages.info(request, f"«{drug}» уже в избранном.")
    return _redirect_back(request, drug)


@login_required
@require_POST
def favorite_remove(request, drug_id):
    drug = get_object_or_404(Drug, pk=drug_id)
    Favorite.objects.filter(user=request.user, drug=drug).delete()
    messages.info(request, f"«{drug}» убран из избранного.")
    return _redirect_back(request, "favorites:list")


@login_required
def notification_list(request):
    page = Paginator(request.user.notifications.all(), 20).get_page(request.GET.get("page"))
    return render(request, "favorites/notification_list.html", {"page": page})


@login_required
@require_POST
def notification_read(request, pk):
    notification = get_object_or_404(request.user.notifications, pk=pk)
    notification.is_read = True
    notification.save(update_fields=["is_read"])
    return redirect("favorites:notifications")


@login_required
@require_POST
def notification_read_all(request):
    updated = request.user.notifications.filter(is_read=False).update(is_read=True)
    messages.info(request, f"Отмечено прочитанными: {updated}.")
    return redirect("favorites:notifications")
