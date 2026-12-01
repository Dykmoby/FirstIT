from django.urls import path

from . import views

urlpatterns = [
    path("receipts/new/", views.receipt_register, name="receipt_register"),
]
