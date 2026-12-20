from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class ShopUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Контакты", {"fields": ("phone",)}),)
    list_display = ("username", "first_name", "last_name", "email", "phone", "is_staff")
