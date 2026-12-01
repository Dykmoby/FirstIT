import csv

from django.contrib import admin
from django.http import HttpResponse
from django.utils import timezone

from .models import Receipt


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "fn", "fd", "fp", "purchased_at", "amount", "status", "created_at"]
    list_filter = ["status", "created_at"]
    search_fields = ["fn", "fd", "fp", "user__username", "user__email"]
    fields = [
        "user",
        "fn",
        "fd",
        "fp",
        "purchased_at",
        "amount",
        "created_at",
        "status",
        "rejection_reason",
    ]
    readonly_fields = ["user", "fn", "fd", "fp", "purchased_at", "amount", "created_at"]
    actions = ["export_accepted_csv"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Выгрузить принятые чеки в CSV")
    def export_accepted_csv(self, request, queryset):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="accepted_receipts.csv"'
        response.write("\ufeff")  # BOM: без него Excel откроет кириллицу кракозябрами

        writer = csv.writer(response, delimiter=";")
        writer.writerow(["ID", "Пользователь", "ФН", "ФД", "ФП", "Дата покупки", "Сумма", "Дата регистрации"])
        for receipt in queryset.filter(status=Receipt.Status.ACCEPTED).select_related("user"):
            writer.writerow([
                receipt.pk,
                receipt.user.username,
                receipt.fn,
                receipt.fd,
                receipt.fp,
                timezone.localtime(receipt.purchased_at).strftime("%d.%m.%Y %H:%M"),
                receipt.amount,
                timezone.localtime(receipt.created_at).strftime("%d.%m.%Y %H:%M"),
            ])
        return response
