from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .forms import StandbyRotationEntryFormSet, StandbyRotationWeekForm
from .models import StandbyRotationEntry
from .services import get_dashboard_week, get_live_week, serialize_week


def _flatten_error_messages(error_data):
    messages = []
    if isinstance(error_data, dict):
        for field_errors in error_data.values():
            for item in field_errors:
                messages.append(item.get("message", str(item)))
    elif isinstance(error_data, list):
        for item in error_data:
            messages.append(item.get("message", str(item)))
    return messages


@require_GET
def public_board(request):
    week = get_live_week()
    # Only show available personnel on public board
    entries = (
        week.entries.filter(is_available=True).order_by("order", "name")
        if week
        else []
    )
    # Build payload with filtered entries
    payload = serialize_week(week)
    payload["entries"] = [
        {
            "id": entry.id,
            "order": entry.order,
            "name": entry.name,
            "technology": entry.technology,
            "primary_number": entry.primary_number,
            "backup_name": entry.backup_name,
            "backup_number": entry.backup_number,
            "is_available": entry.is_available,
        }
        for entry in entries
    ]
    payload["metrics"]["total"] = len(entries)
    payload["metrics"]["available"] = len(entries)  # All shown are available

    context = {
        "week": week,
        "entries": entries,
        "rotation_payload": payload,
    }
    return render(request, "rotations/public_board.html", context)


@user_passes_test(lambda user: user.is_staff, login_url=reverse_lazy("login"))
@require_http_methods(["GET", "POST"])
def dashboard(request):
    week = get_dashboard_week()

    if request.method == "POST":
        week_form = StandbyRotationWeekForm(request.POST, instance=week)
        if week.pk:
            formset = StandbyRotationEntryFormSet(request.POST, instance=week, prefix="entries")
        else:
            formset = StandbyRotationEntryFormSet(request.POST, prefix="entries")
        is_ajax = request.headers.get("x-requested-with") == "XMLHttpRequest"
        if week_form.is_valid() and formset.is_valid():
            week = week_form.save()
            formset.instance = week
            formset.save()
            messages.success(request, "Standby rotation updated successfully.")
            if is_ajax:
                return JsonResponse({"status": "ok", "week": serialize_week(week)})
            return redirect("rotations:dashboard")
        if is_ajax:
            return JsonResponse(
                {
                    "status": "error",
                    "week_errors": _flatten_error_messages(week_form.errors.get_json_data()),
                    "entry_errors": [
                        _flatten_error_messages(form.errors.get_json_data())
                        for form in formset.forms
                        if form.errors
                    ],
                    "formset_errors": _flatten_error_messages(formset.non_form_errors().get_json_data()),
                },
                status=400,
            )
    else:
        week_form = StandbyRotationWeekForm(instance=week)
        if week.pk:
            formset = StandbyRotationEntryFormSet(instance=week, prefix="entries")
        else:
            formset = StandbyRotationEntryFormSet(prefix="entries")

    context = {
        "week": week,
        "week_form": week_form,
        "formset": formset,
        "entries": week.entries.all().order_by("order", "name") if week.pk else [],
        "rotation_payload": serialize_week(week),
    }
    return render(request, "rotations/dashboard.html", context)


@require_GET
def rotation_api(request):
    week = get_live_week()
    payload = serialize_week(week)
    # Filter to only available entries for public API
    available_entries = [e for e in payload["entries"] if e["is_available"]]
    payload["entries"] = available_entries
    payload["metrics"]["total"] = len(available_entries)
    payload["metrics"]["available"] = len(available_entries)
    return JsonResponse(payload)


@user_passes_test(lambda user: user.is_staff, login_url=reverse_lazy("login"))
@require_POST
def delete_entry(request, entry_id):
    """Delete a single standby rotation entry via AJAX."""
    entry = get_object_or_404(StandbyRotationEntry, id=entry_id)
    week = entry.week
    entry.delete()
    return JsonResponse({
        "status": "ok",
        "deleted_id": entry_id,
        "week": serialize_week(week),
    })
