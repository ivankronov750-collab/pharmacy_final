from django.urls import path

from . import views

app_name = "favorites"

urlpatterns = [
    path("favorites/", views.favorite_list, name="list"),
    path("favorites/add/<int:drug_id>/", views.favorite_add, name="add"),
    path("favorites/remove/<int:drug_id>/", views.favorite_remove, name="remove"),
    path("notifications/", views.notification_list, name="notifications"),
    path("notifications/read-all/", views.notification_read_all, name="notifications_read_all"),
    path("notifications/<int:pk>/read/", views.notification_read, name="notification_read"),
]
