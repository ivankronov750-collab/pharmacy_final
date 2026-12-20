from django.urls import include, path
from rest_framework import filters, permissions, viewsets
from rest_framework.pagination import PageNumberPagination
from rest_framework.routers import DefaultRouter

from .models import Category, Drug
from .serializers import CategorySerializer, ProductSerializer


class ProductPagination(PageNumberPagination):
    page_size = 8


class LowerSearchFilter(filters.SearchFilter):
    """Поиск без учёта регистра, в том числе для кириллицы.

    SQLite различает регистр кириллицы в LIKE, поэтому, как и на сайте, ищем по полю
    search_index (оно хранится в нижнем регистре) и приводим к нижнему регистру запрос.
    """

    def get_search_terms(self, request):
        return [term.lower() for term in super().get_search_terms(request)]


class StableOrderingFilter(filters.OrderingFilter):
    """Сортировка с добавлением pk: порядок одинаковых цен не «прыгает» между страницами."""

    def filter_queryset(self, request, queryset, view):
        queryset = super().filter_queryset(request, queryset, view)
        return queryset.order_by(*queryset.query.order_by, "pk")


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/catalog/products/ — каталог.

    Параметры: search, category=<slug>, release_form=<код>, prescription=1|0 (рецептурные),
    in_stock=1, ordering=name|price|-price|-created_at, page.
    """

    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]  # каталог открыт всем, остальное по умолчанию закрыто
    pagination_class = ProductPagination
    filter_backends = [LowerSearchFilter, StableOrderingFilter]
    search_fields = ["search_index"]
    ordering_fields = ["price", "name", "created_at"]
    ordering = ["name"]

    def get_queryset(self):
        queryset = Drug.objects.filter(is_active=True).select_related("category", "substance")
        params = self.request.query_params
        category = params.get("category")
        if category:
            queryset = queryset.filter(category__slug=category)
        release_form = params.get("release_form")
        if release_form:
            queryset = queryset.filter(release_form=release_form)
        prescription = params.get("prescription")
        if prescription in ("1", "true"):
            queryset = queryset.filter(requires_prescription=True)
        elif prescription in ("0", "false"):
            queryset = queryset.filter(requires_prescription=False)
        if params.get("in_stock") in ("1", "true"):
            queryset = queryset.filter(stock__gt=0)
        return queryset


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [permissions.AllowAny]


router = DefaultRouter()
router.register("products", ProductViewSet, basename="product")
router.register("categories", CategoryViewSet, basename="category")

urlpatterns = [path("", include(router.urls))]
