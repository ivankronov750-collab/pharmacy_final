from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from django.urls import path
from rest_framework import generics, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import Drug
from catalog.serializers import ProductSerializer

from .models import Favorite
from .serializers import NotificationSerializer


class FavoriteListView(generics.ListAPIView):
    """GET /api/favorites/ — избранные препараты текущего пользователя (без пагинации)."""

    serializer_class = ProductSerializer
    pagination_class = None

    def get_queryset(self):
        return Drug.objects.filter(
            is_active=True, favorited_by__user=self.request.user
        ).select_related("category", "substance").order_by("-favorited_by__created_at", "pk")


class FavoriteDetailView(APIView):
    """PUT — добавить в избранное, DELETE — убрать. Оба вызова можно повторять безопасно."""

    def put(self, request, product_id):
        drug = get_object_or_404(Drug, pk=product_id, is_active=True)
        try:
            _, created = Favorite.objects.get_or_create(user=request.user, drug=drug)
        except IntegrityError:  # два запроса одновременно: второй увидит уже созданную запись
            created = False
        return Response(
            {"product_id": drug.pk, "is_favorite": True},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def delete(self, request, product_id):
        Favorite.objects.filter(user=request.user, drug_id=product_id).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class NotificationPagination(PageNumberPagination):
    page_size = 20


class NotificationListView(generics.ListAPIView):
    """GET /api/notifications/ — уведомления текущего пользователя, новые сверху."""

    serializer_class = NotificationSerializer
    pagination_class = NotificationPagination

    def get_queryset(self):
        return self.request.user.notifications.all()


class UnreadCountView(APIView):
    """GET /api/notifications/unread-count/ — число для значка в шапке."""

    def get(self, request):
        return Response({"count": request.user.notifications.filter(is_read=False).count()})


class NotificationReadView(APIView):
    def post(self, request, pk):
        notification = get_object_or_404(request.user.notifications, pk=pk)
        if not notification.is_read:
            notification.is_read = True
            notification.save(update_fields=["is_read"])
        return Response(NotificationSerializer(notification).data)


class NotificationReadAllView(APIView):
    def post(self, request):
        updated = request.user.notifications.filter(is_read=False).update(is_read=True)
        return Response({"updated": updated})


urlpatterns = [
    path("favorites/", FavoriteListView.as_view()),
    path("favorites/<int:product_id>/", FavoriteDetailView.as_view()),
    path("notifications/", NotificationListView.as_view()),
    path("notifications/unread-count/", UnreadCountView.as_view()),
    path("notifications/read-all/", NotificationReadAllView.as_view()),
    path("notifications/<int:pk>/read/", NotificationReadView.as_view()),
]
