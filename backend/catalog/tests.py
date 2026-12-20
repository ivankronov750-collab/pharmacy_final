from decimal import Decimal

from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from .models import ActiveSubstance, Category, Drug


class CatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.pain = Category.objects.create(name="Обезболивающие", slug="pain")
        cls.allergy = Category.objects.create(name="Аллергия", slug="allergy")
        cls.ibuprofen = ActiveSubstance.objects.create(name="Ибупрофен", slug="ibuprofen")
        cls.loratadine = ActiveSubstance.objects.create(name="Лоратадин", slug="loratadine")
        cls.nurofen = cls.make_drug("Ибупрофен форте", "ibuprofen-forte", cls.pain, cls.ibuprofen,
                                    price="240", stock=5)
        cls.syrup = cls.make_drug("Лоратадин детский", "loratadine-syrup", cls.allergy,
                                  cls.loratadine, release_form=Drug.ReleaseForm.SYRUP, price="260", stock=0)
        cls.hidden = cls.make_drug("Снятый с продажи", "hidden", cls.pain, cls.ibuprofen,
                                   price="100", is_active=False)

    @staticmethod
    def make_drug(name, slug, category, substance, price="100", stock=1, **extra):
        return Drug.objects.create(
            category=category, substance=substance, name=name, slug=slug,
            price=Decimal(price), stock=stock, **extra,
        )

    def get_list(self, **params):
        return self.client.get(reverse("catalog:drug_list"), params)

    def test_inactive_drug_is_hidden(self):
        self.assertContains(self.get_list(), self.nurofen.name)
        self.assertNotContains(self.get_list(), self.hidden.name)
        self.assertEqual(self.client.get(self.hidden.get_absolute_url()).status_code, 404)

    def test_category_filter(self):
        response = self.client.get(self.allergy.get_absolute_url())
        self.assertContains(response, self.syrup.name)
        self.assertNotContains(response, self.nurofen.name)

    def test_filter_by_release_form_and_substance(self):
        response = self.get_list(release_form="syrup")
        self.assertContains(response, self.syrup.name)
        self.assertNotContains(response, self.nurofen.name)
        response = self.get_list(substance="ibuprofen")
        self.assertContains(response, self.nurofen.name)
        self.assertNotContains(response, self.syrup.name)

    def test_search_ignores_case_for_cyrillic(self):
        for query in ("ИБУПРОФЕН", "ибупрофен", "Форте"):
            response = self.get_list(q=query)
            self.assertContains(response, self.nurofen.name)
            self.assertNotContains(response, self.syrup.name)

    def test_search_covers_active_substance_name(self):
        self.assertContains(self.get_list(q="лоратадин"), self.syrup.name)

    def test_sorting_by_price(self):
        cheap = [d.pk for d in self.get_list(sort="cheap").context["page"]]
        expensive = [d.pk for d in self.get_list(sort="expensive").context["page"]]
        self.assertEqual(cheap, [self.nurofen.pk, self.syrup.pk])
        self.assertEqual(expensive, [self.syrup.pk, self.nurofen.pk])

    def test_pagination(self):
        for number in range(10):
            self.make_drug(f"Витамин {number}", f"vit-{number}", self.pain, self.ibuprofen)
        response = self.get_list(page=2)
        self.assertEqual(response.context["page"].number, 2)
        self.assertEqual(len(response.context["page"].object_list), 4)  # 12 активных: 8 + 4

    def test_invalid_parameters_do_not_break_page(self):
        for params in ({"page": "abc"}, {"page": 999}, {"sort": "password"},
                       {"substance": "nope"}, {"release_form": "x"}, {"q": "я" * 500}):
            self.assertEqual(self.get_list(**params).status_code, 200, params)

    def test_drug_page_shows_stock_and_prescription_badge(self):
        rx = self.make_drug("Рецептурный", "rx", self.pain, self.ibuprofen, requires_prescription=True)
        self.assertContains(self.client.get(self.syrup.get_absolute_url()), "Нет в наличии")
        self.assertContains(self.client.get(rx.get_absolute_url()), "по рецепту")

    def test_price_must_be_positive(self):
        with self.assertRaises(IntegrityError):
            self.make_drug("Бесплатно", "free", self.pain, self.ibuprofen, price="0")
