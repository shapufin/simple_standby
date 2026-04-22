from django.contrib import admin

from .models import StandbyRotationEntry, StandbyRotationWeek


class StandbyRotationEntryInline(admin.TabularInline):
    model = StandbyRotationEntry
    extra = 1
    fields = ["order", "name", "technology", "primary_number", "backup_name", "backup_number", "is_available"]
    show_change_link = True


@admin.register(StandbyRotationWeek)
class StandbyRotationWeekAdmin(admin.ModelAdmin):
    list_display = ("title", "start_date", "end_date", "is_active", "updated_at")
    list_filter = ("is_active", "start_date")
    search_fields = ("title", "notes")
    inlines = [StandbyRotationEntryInline]


@admin.register(StandbyRotationEntry)
class StandbyRotationEntryAdmin(admin.ModelAdmin):
    list_display = ("name", "technology", "primary_number", "backup_name", "backup_number", "is_available", "order", "week")
    list_filter = ("week", "is_available")
    search_fields = ("name", "technology", "primary_number", "backup_name", "backup_number")
