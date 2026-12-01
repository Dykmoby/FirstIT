from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models

DUPLICATE_RECEIPT_MESSAGE = "Этот чек уже зарегистрирован."


class Receipt(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "На проверке"
        ACCEPTED = "accepted", "Принят"
        REJECTED = "rejected", "Отклонён"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="receipts",
        verbose_name="пользователь",
    )
    fn = models.CharField(
        "ФН",
        max_length=16,
        validators=[RegexValidator(r"^\d{16}$", "ФН состоит из 16 цифр.")],
    )
    fd = models.CharField(
        "ФД",
        max_length=10,
        validators=[RegexValidator(r"^\d{1,10}$", "ФД состоит из цифр, не больше 10.")],
    )
    fp = models.CharField(
        "ФП",
        max_length=10,
        validators=[RegexValidator(r"^\d{1,10}$", "ФП состоит из цифр, не больше 10.")],
    )
    purchased_at = models.DateTimeField("дата и время покупки")
    amount = models.DecimalField("сумма", max_digits=12, decimal_places=2)
    status = models.CharField(
        "статус",
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
    )
    rejection_reason = models.TextField("причина отказа", blank=True)
    created_at = models.DateTimeField("дата регистрации", auto_now_add=True)

    class Meta:
        verbose_name = "чек"
        verbose_name_plural = "чеки"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["fn", "fd", "fp"],
                name="unique_receipt_fiscal_data",
                violation_error_message=DUPLICATE_RECEIPT_MESSAGE,
            ),
        ]

    def __str__(self):
        return f"Чек ФН {self.fn}, ФД {self.fd}"

    def clean(self):
        if self.status == self.Status.REJECTED and not self.rejection_reason.strip():
            raise ValidationError({"rejection_reason": "Укажите причину отказа."})
        if self.status != self.Status.REJECTED:
            self.rejection_reason = ""
