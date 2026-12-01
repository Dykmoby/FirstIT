from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_http_methods

from .forms import ReceiptForm
from .models import DUPLICATE_RECEIPT_MESSAGE


@login_required
def receipt_list(request):
    page = Paginator(request.user.receipts.all(), 10).get_page(request.GET.get("page"))
    page_numbers = page.paginator.get_elided_page_range(page.number, on_each_side=1, on_ends=1)
    return render(request, "receipts/list.html", {"page": page, "page_numbers": page_numbers})


@login_required
@require_http_methods(["GET", "POST"])
def receipt_register(request):
    if request.method == "GET":
        period = {"promo_start": settings.PROMO_START, "promo_end": settings.PROMO_END}
        return render(request, "receipts/register.html", period)

    form = ReceiptForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"errors": _error_messages(form)}, status=400)

    receipt = form.save(commit=False)
    receipt.user = request.user
    try:
        with transaction.atomic():
            receipt.save()
    except IntegrityError:
        return JsonResponse({"errors": {"__all__": [DUPLICATE_RECEIPT_MESSAGE]}}, status=400)
    return JsonResponse({"id": receipt.pk}, status=201)


@require_GET
def api_receipts(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Требуется авторизация."}, status=401)

    receipts = request.user.receipts.values(
        "id", "fn", "fd", "fp", "purchased_at", "amount", "status", "rejection_reason", "created_at"
    )
    return JsonResponse({"receipts": list(receipts)})


def _error_messages(form):
    return {
        field: [error["message"] for error in errors]
        for field, errors in form.errors.get_json_data().items()
    }
