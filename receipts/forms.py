from decimal import Decimal

from django import forms
from django.conf import settings
from django.utils import timezone

from .models import Receipt

MIN_AMOUNT = Decimal("1000")


class ReceiptForm(forms.ModelForm):
    class Meta:
        model = Receipt
        fields = ["fn", "fd", "fp", "purchased_at", "amount"]

    def clean_purchased_at(self):
        purchased_at = self.cleaned_data["purchased_at"]
        if purchased_at > timezone.now():
            raise forms.ValidationError("Дата покупки не может быть в будущем.")

        start, end = settings.PROMO_START, settings.PROMO_END
        if not start <= timezone.localtime(purchased_at).date() <= end:
            raise forms.ValidationError(
                f"Покупка должна быть сделана в период акции: "
                f"с {start:%d.%m.%Y} по {end:%d.%m.%Y}."
            )
        return purchased_at

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount < MIN_AMOUNT:
            raise forms.ValidationError(f"Сумма чека должна быть не меньше {MIN_AMOUNT:.0f} ₽.")
        return amount
