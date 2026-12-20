from django.dispatch import Signal

# Посылается, когда остаток препарата вырос с 0 до положительного значения.
# Аргумент: drug — препарат. Подписывается приложение favorites (уведомления).
stock_replenished = Signal()
