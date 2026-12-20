from django.contrib import admin

from .models import ActiveSubstance, Category, Drug


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(ActiveSubstance)
class ActiveSubstanceAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Drug)
class DrugAdmin(admin.ModelAdmin):
    list_display = (
        "name", "dosage", "release_form", "substance", "category",
        "requires_prescription", "price", "stock", "is_active",
    )
    list_display_links = ("name",)
    list_editable = ("price", "stock", "is_active")
    list_filter = ("is_active", "requires_prescription", "release_form", "category", "substance")
    search_fields = ("name", "description", "substance__name")
    prepopulated_fields = {"slug": ("name", "dosage")}
    list_select_related = ("category", "substance")
