# ramani: site/admin/app/home/urls.py
from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
]
