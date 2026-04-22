from django.db import models
from django.utils import timezone


class StandbyRotationWeek(models.Model):
    title = models.CharField(max_length=120)
    start_date = models.DateField(default=timezone.localdate)
    end_date = models.DateField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_active", "-start_date", "-updated_at"]
        verbose_name = "Standby rotation week"
        verbose_name_plural = "Standby rotation weeks"

    def __str__(self):
        return self.title


class StandbyRotationEntry(models.Model):
    week = models.ForeignKey(
        StandbyRotationWeek,
        related_name="entries",
        on_delete=models.CASCADE,
    )
    order = models.PositiveIntegerField(default=1)
    name = models.CharField(max_length=120)
    technology = models.CharField(max_length=120)
    primary_number = models.CharField(max_length=32, blank=True)
    backup_name = models.CharField(max_length=120, blank=True, help_text="Name of backup person")
    backup_number = models.CharField(max_length=32, blank=True, help_text="Number of backup person")
    is_available = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Standby rotation entry"
        verbose_name_plural = "Standby rotation entries"

    def __str__(self):
        return f"{self.name} - {self.technology}"
