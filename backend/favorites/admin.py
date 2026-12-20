from django.contrib import admin

from .models import Favorite, Notification


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("user", "drug", "created_at")
    search_fields = ("user__username", "drug__name")
    list_select_related = ("user", "drug")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "text", "created_at", "is_read")
    list_filter = ("is_read",)
    search_fields = ("user__username", "text")
    list_select_related = ("user",)
