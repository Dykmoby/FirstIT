from django.contrib import admin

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

    def has_add_permission(self, request):
        return False
