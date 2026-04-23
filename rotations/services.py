from datetime import timedelta

from django.utils import timezone

from .models import StandbyRotationEntry, StandbyRotationWeek


DEFAULT_ENTRIES = [
    {
        "order": 1,
        "name": "Amina Hassan",
        "technology": "Cloud / DevOps",
        "primary_number": "101",
        "backup_name": "Nadia",
        "backup_number": "201",
        "is_available": True,
    },
    {
        "order": 2,
        "name": "Michael Chen",
        "technology": "Backend / API",
        "primary_number": "102",
        "backup_name": "Sam",
        "backup_number": "202",
        "is_available": True,
    },
    {
        "order": 3,
        "name": "Priya Patel",
        "technology": "Frontend / UI",
        "primary_number": "103",
        "backup_name": "Jordan",
        "backup_number": "203",
        "is_available": True,
    },
]


def seed_default_week():
    today = timezone.localdate()
    week = StandbyRotationWeek.objects.create(
        title="Current Standby Rotation",
        start_date=today,
        end_date=today + timedelta(days=6),
        is_active=True,
        notes="Seed data. Use the dashboard to edit this rotation.",
    )
    for item in DEFAULT_ENTRIES:
        StandbyRotationEntry.objects.create(week=week, **item)
    return week


def get_live_week():
    week = (
        StandbyRotationWeek.objects.filter(is_active=True)
        .prefetch_related("entries")
        .order_by("-updated_at", "-start_date")
        .first()
    )
    if week:
        return week

    week = (
        StandbyRotationWeek.objects.prefetch_related("entries")
        .order_by("-updated_at", "-start_date")
        .first()
    )
    if week:
        return week

    return None


def get_dashboard_week():
    week = get_live_week()
    if week:
        return week

    today = timezone.localdate()
    return StandbyRotationWeek(
        title="Current Standby Rotation",
        start_date=today,
        end_date=today + timedelta(days=6),
        is_active=True,
        notes="No rotation exists yet. Use this dashboard to create the first one.",
    )


def serialize_week(week):
    if week is None or not week.pk:
        return {
            "id": None,
            "title": "No active rotation yet",
            "start_date": None,
            "end_date": None,
            "is_active": False,
            "notes": "Create the first rotation from the admin dashboard.",
            "updated_at": None,
            "entries": [],
            "metrics": {
                "total": 0,
                "available": 0,
            },
        }

    entries = [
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
        for entry in week.entries.all().order_by("order", "name")
    ]
    return {
        "id": week.id,
        "title": week.title,
        "start_date": week.start_date.isoformat() if week.start_date else None,
        "end_date": week.end_date.isoformat() if week.end_date else None,
        "is_active": week.is_active,
        "notes": week.notes,
        "updated_at": timezone.localtime(week.updated_at).strftime("%b %d, %Y %I:%M %p") if week.updated_at else None,
        "entries": entries,
        "metrics": {
            "total": len(entries),
            "available": sum(1 for entry in entries if entry["is_available"]),
        },
    }
