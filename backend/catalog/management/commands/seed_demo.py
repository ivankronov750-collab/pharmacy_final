import io
from decimal import Decimal

from django.contrib.auth.models import Group, Permission
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw

from accounts.models import User
from catalog.models import ActiveSubstance, Category, Drug
from favorites.models import Favorite
from orders.models import PickupPoint

CATEGORIES = [
    ("Обезболивающие и жаропонижающие", "analgesics"),
    ("Простуда и грипп", "cold"),
    ("Сердце и давление", "heart"),
    ("Желудок и кишечник", "digestive"),
    ("Аллергия", "allergy"),
    ("Антибиотики", "antibiotics"),
    ("Витамины", "vitamins"),
]

SUBSTANCES = [
    ("Парацетамол", "paracetamol"),
    ("Ибупрофен", "ibuprofen"),
    ("Ацетилсалициловая кислота", "aspirin"),
    ("Ксилометазолин", "xylometazoline"),
    ("Амлодипин", "amlodipine"),
    ("Лизиноприл", "lisinopril"),
    ("Омепразол", "omeprazole"),
    ("Лоперамид", "loperamide"),
    ("Лоратадин", "loratadine"),
    ("Цетиризин", "cetirizine"),
    ("Амоксициллин", "amoxicillin"),
    ("Азитромицин", "azithromycin"),
    ("Аскорбиновая кислота", "ascorbic-acid"),
    ("Холекальциферол", "cholecalciferol"),
]

PICKUP_POINTS = [
    ("Аптека на Красном проспекте", "г. Новосибирск, Красный проспект, 25", "ежедневно 8:00–22:00"),
    ("Аптека на Октябрьской", "г. Новосибирск, ул. Октябрьская, 40", "пн–пт 9:00–20:00, сб 10:00–18:00"),
    ("Аптека в Академгородке", "г. Новосибирск, пр. Академика Лаврентьева, 6", "ежедневно 9:00–21:00"),
]

R = Drug.ReleaseForm
# (название, slug, категория, вещество, форма выпуска, дозировка, рецептурный, цена, остаток)
DRUGS = [
    ("Парацетамол", "paracetamol-500-tab", "analgesics", "paracetamol", R.TABLETS, "500 мг", False, "89", 120),
    ("Парацетамол детский", "paracetamol-syrup", "analgesics", "paracetamol", R.SYRUP, "120 мг/5 мл", False, "190", 35),
    ("Ибупрофен", "ibuprofen-200-tab", "analgesics", "ibuprofen", R.TABLETS, "200 мг", False, "140", 80),
    ("Ибупрофен", "ibuprofen-400-caps", "analgesics", "ibuprofen", R.CAPSULES, "400 мг", False, "235", 40),
    ("Ацетилсалициловая кислота", "aspirin-500-tab", "analgesics", "aspirin", R.TABLETS, "500 мг", False, "65", 0),
    ("Ксилометазолин", "xylometazoline-drops", "cold", "xylometazoline", R.DROPS, "0,1 %", False, "120", 60),
    ("Ксилометазолин", "xylometazoline-spray", "cold", "xylometazoline", R.SPRAY, "0,1 %", False, "170", 25),
    ("Порошок от простуды", "cold-powder", "cold", "paracetamol", R.POWDER, "650 мг", False, "310", 45),
    ("Амлодипин", "amlodipine-5-tab", "heart", "amlodipine", R.TABLETS, "5 мг", True, "210", 30),
    ("Амлодипин", "amlodipine-10-tab", "heart", "amlodipine", R.TABLETS, "10 мг", True, "320", 12),
    ("Лизиноприл", "lisinopril-10-tab", "heart", "lisinopril", R.TABLETS, "10 мг", True, "180", 28),
    ("Лизиноприл", "lisinopril-20-tab", "heart", "lisinopril", R.TABLETS, "20 мг", True, "260", 0),
    ("Омепразол", "omeprazole-20-caps", "digestive", "omeprazole", R.CAPSULES, "20 мг", False, "150", 55),
    ("Омепразол", "omeprazole-40-caps", "digestive", "omeprazole", R.CAPSULES, "40 мг", False, "290", 18),
    ("Лоперамид", "loperamide-caps", "digestive", "loperamide", R.CAPSULES, "2 мг", False, "110", 70),
    ("Лоратадин", "loratadine-10-tab", "allergy", "loratadine", R.TABLETS, "10 мг", False, "175", 0),
    ("Лоратадин", "loratadine-syrup", "allergy", "loratadine", R.SYRUP, "5 мг/5 мл", False, "260", 14),
    ("Цетиризин", "cetirizine-10-tab", "allergy", "cetirizine", R.TABLETS, "10 мг", False, "195", 65),
    ("Цетиризин", "cetirizine-drops", "allergy", "cetirizine", R.DROPS, "10 мг/мл", False, "340", 20),
    ("Амоксициллин", "amoxicillin-500-caps", "antibiotics", "amoxicillin", R.CAPSULES, "500 мг", True, "270", 22),
    ("Амоксициллин", "amoxicillin-powder", "antibiotics", "amoxicillin", R.POWDER, "250 мг/5 мл", True, "330", 9),
    ("Азитромицин", "azithromycin-500-tab", "antibiotics", "azithromycin", R.TABLETS, "500 мг", True, "410", 16),
    ("Аскорбиновая кислота", "ascorbic-100-tab", "vitamins", "ascorbic-acid", R.TABLETS, "100 мг", False, "55", 150),
    ("Витамин D3", "vitamin-d3-drops", "vitamins", "cholecalciferol", R.DROPS, "15 000 МЕ/мл", False, "380", 33),
    ("Витамин D3", "vitamin-d3-caps", "vitamins", "cholecalciferol", R.CAPSULES, "2 000 МЕ", False, "450", 41),
]

DESCRIPTION = "Учебный пример для лабораторной работы. Перед применением прочитайте инструкцию и проконсультируйтесь с врачом."
ICON_COLORS = ["#2f9e44", "#1c7ed6", "#e8590c", "#ae3ec9", "#0ca678", "#d6336c"]
# Какие препараты получают сгенерированное фото (остальные показываются с заглушкой).
PHOTO_EVERY = 3

MANAGER_PERMISSIONS = [
    ("orders", "view_order"),
    ("orders", "change_order"),
    ("orders", "view_orderitem"),
    ("catalog", "view_drug"),
    ("catalog", "change_drug"),
]

DEMO_USERS = [
    # логин, пароль, поля пользователя
    ("buyer", "Buyer-2026", {"first_name": "Анна", "last_name": "Покупателева", "email": "buyer@example.com"}),
    ("manager", "Manager-2026", {"first_name": "Михаил", "last_name": "Менеджеров", "is_staff": True}),
    ("admin", "Admin-2026", {"is_staff": True, "is_superuser": True, "email": "admin@example.com"}),
]


def make_icon(color):
    """Простая картинка-«упаковка» с крестом: фото для демонстрации."""
    image = Image.new("RGB", (600, 400), "#f1f8f4")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((170, 90, 430, 310), radius=24, fill=color)
    draw.rectangle((285, 130, 315, 270), fill="white")
    draw.rectangle((230, 185, 370, 215), fill="white")
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


class Command(BaseCommand):
    help = "Заполняет базу демонстрационными данными: каталог, пункты выдачи, пользователи. Повторный запуск безопасен."

    def handle(self, *args, **options):
        categories = {
            slug: Category.objects.get_or_create(slug=slug, defaults={"name": name})[0]
            for name, slug in CATEGORIES
        }
        substances = {
            slug: ActiveSubstance.objects.get_or_create(slug=slug, defaults={"name": name})[0]
            for name, slug in SUBSTANCES
        }
        for name, address, hours in PICKUP_POINTS:
            PickupPoint.objects.get_or_create(
                name=name, defaults={"address": address, "working_hours": hours}
            )

        new_drugs = 0
        for index, row in enumerate(DRUGS):
            name, slug, category, substance, form, dosage, prescription, price, stock = row
            drug, is_new = Drug.objects.get_or_create(
                slug=slug,
                defaults={
                    "category": categories[category],
                    "substance": substances[substance],
                    "name": name,
                    "dosage": dosage,
                    "release_form": form,
                    "requires_prescription": prescription,
                    "price": Decimal(price),
                    "stock": stock,
                    "description": DESCRIPTION,
                },
            )
            new_drugs += is_new
            if index % PHOTO_EVERY == 0 and not drug.image:
                icon = make_icon(ICON_COLORS[index % len(ICON_COLORS)])
                drug.image.save(f"{slug}.png", ContentFile(icon), save=True)

        group, _ = Group.objects.get_or_create(name="Менеджеры")
        group.permissions.set(
            Permission.objects.get(content_type__app_label=app, codename=codename)
            for app, codename in MANAGER_PERMISSIONS
        )

        new_users = 0
        users = {}
        for username, password, fields in DEMO_USERS:
            user, is_new = User.objects.get_or_create(username=username, defaults=fields)
            if is_new:
                user.set_password(password)
                user.save()
                new_users += 1
            users[username] = user
        users["manager"].groups.add(group)

        # У покупателя в избранном препарат, которого нет в наличии: для демонстрации уведомлений.
        Favorite.objects.get_or_create(
            user=users["buyer"], drug=Drug.objects.get(slug="loratadine-10-tab")
        )

        self.stdout.write(self.style.SUCCESS(
            f"Готово. Новых препаратов: {new_drugs}, новых пользователей: {new_users}"
        ))
