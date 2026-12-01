from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods

from .forms import ReceiptForm
from .models import DUPLICATE_RECEIPT_MESSAGE


@login_required
@require_http_methods(["GET", "POST"])
def receipt_register(request):
    if request.method == "GET":
        return render(request, "receipts/register.html", {"form": ReceiptForm()})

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


def _error_messages(form):
    return {
        field: [error["message"] for error in errors]
        for field, errors in form.errors.get_json_data().items()
    }
