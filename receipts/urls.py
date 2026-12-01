from django.urls import path

from . import views

urlpatterns = [
    path("", views.receipt_list, name="receipt_list"),
    path("receipts/new/", views.receipt_register, name="receipt_register"),
    path("api/receipts/", views.api_receipts, name="api_receipts"),
]
