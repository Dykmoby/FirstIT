from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .forms import ReceiptForm
from .models import DUPLICATE_RECEIPT_MESSAGE, Receipt

PROMO = override_settings(PROMO_START=date(2026, 1, 1), PROMO_END=date(2026, 3, 31))


def receipt_data(**overrides):
    data = {
        "fn": "9960440300000001",
        "fd": "12345",
        "fp": "1234567890",
        "purchased_at": "2026-02-15T14:30",
        "amount": "1500.50",
    }
    data.update(overrides)
    return data


@PROMO
class ReceiptFormTests(TestCase):
    def assert_invalid(self, field, **overrides):
        form = ReceiptForm(data=receipt_data(**overrides))
        self.assertFalse(form.is_valid())
        self.assertIn(field, form.errors)

    def test_valid_data(self):
        self.assertTrue(ReceiptForm(data=receipt_data()).is_valid())

    def test_required_fields(self):
        form = ReceiptForm(data={})
        self.assertFalse(form.is_valid())
        self.assertEqual(set(form.errors), {"fn", "fd", "fp", "purchased_at", "amount"})

    def test_amount_below_minimum(self):
        self.assert_invalid("amount", amount="999.99")

    def test_amount_exactly_minimum(self):
        self.assertTrue(ReceiptForm(data=receipt_data(amount="1000")).is_valid())

    def test_amount_with_too_many_decimals(self):
        self.assert_invalid("amount", amount="1500.555")

    def test_purchase_before_promo(self):
        self.assert_invalid("purchased_at", purchased_at="2025-12-31T23:59")

    def test_purchase_after_promo(self):
        self.assert_invalid("purchased_at", purchased_at="2026-04-01T00:00")

    def test_promo_boundaries_are_inclusive_in_local_time(self):
        for purchased_at in ["2026-01-01T00:00", "2026-03-31T23:59"]:
            with self.subTest(purchased_at=purchased_at):
                form = ReceiptForm(data=receipt_data(purchased_at=purchased_at))
                self.assertTrue(form.is_valid(), form.errors)

    @override_settings(PROMO_END=date(2100, 1, 1))
    def test_purchase_in_future(self):
        tomorrow = timezone.localtime() + timedelta(days=1)
        self.assert_invalid("purchased_at", purchased_at=tomorrow.strftime("%Y-%m-%dT%H:%M"))

    def test_fiscal_fields_must_be_digits(self):
        cases = [
            ("fn", "123"),
            ("fn", "99604403000000AB"),
            ("fd", "12a45"),
            ("fd", "12345678901"),
            ("fp", "-1"),
        ]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                self.assert_invalid(field, **{field: value})


@PROMO
class ReceiptRegisterViewTests(TestCase):
    url = reverse("receipt_register")

    def setUp(self):
        self.user = User.objects.create_user("buyer", password="pass")
        self.client.force_login(self.user)

    def create_existing_receipt(self):
        other = User.objects.create_user("other", password="pass")
        Receipt.objects.create(
            user=other,
            fn="9960440300000001",
            fd="12345",
            fp="1234567890",
            purchased_at=timezone.now(),
            amount=1500,
        )

    def test_get_renders_form(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.context["form"], ReceiptForm)

    def test_creates_pending_receipt_for_current_user(self):
        response = self.client.post(self.url, receipt_data(status="accepted"))

        self.assertEqual(response.status_code, 201)
        receipt = Receipt.objects.get()
        self.assertEqual(receipt.user, self.user)
        self.assertEqual(receipt.status, Receipt.Status.PENDING)

    def test_invalid_data_returns_field_errors(self):
        response = self.client.post(self.url, receipt_data(amount="10"))

        self.assertEqual(response.status_code, 400)
        self.assertIn("amount", response.json()["errors"])
        self.assertFalse(Receipt.objects.exists())

    def test_duplicate_receipt_returns_clear_message(self):
        self.create_existing_receipt()

        response = self.client.post(self.url, receipt_data())

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["errors"]["__all__"], [DUPLICATE_RECEIPT_MESSAGE])
        self.assertEqual(Receipt.objects.count(), 1)

    def test_duplicate_caught_by_database_returns_clear_message(self):
        self.create_existing_receipt()

        with patch.object(ReceiptForm, "validate_unique"):
            response = self.client.post(self.url, receipt_data())

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["errors"]["__all__"], [DUPLICATE_RECEIPT_MESSAGE])
        self.assertEqual(Receipt.objects.count(), 1)

    def test_anonymous_user_is_redirected_to_login(self):
        self.client.logout()

        response = self.client.post(self.url, receipt_data())

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)
        self.assertFalse(Receipt.objects.exists())
