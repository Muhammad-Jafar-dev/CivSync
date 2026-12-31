"""Data access layer. Reports module: one citizen submission each, with optional photographs."""
import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone


def new_reference_number():
    """Example: CS-261224-A1B2C3 (date in Pakistan plus a random part, unique in the database)."""
    return f"CS-{timezone.localdate():%y%m%d}-{secrets.token_hex(3).upper()}"


class Report(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "Submitted"
        PENDING_ADMIN_REVIEW = "PendingAdminReview"
        LINKED_TO_INCIDENT = "LinkedToIncident"
        CLOSED = "Closed"

    reference_number = models.CharField(max_length=20, unique=True, default=new_reference_number)
    citizen = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="reports"
    )
    incident = models.ForeignKey(
        "incidents.Incident", on_delete=models.PROTECT, related_name="reports"
    )
    description = models.CharField(max_length=1000)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.SUBMITTED)
    is_confirmed = models.BooleanField(default=False)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "reports"
        ordering = ["-submitted_at"]

    def __str__(self):
        return self.reference_number


class Photo(models.Model):
    report = models.ForeignKey(
        Report, null=True, blank=True, on_delete=models.CASCADE, related_name="photos"
    )
    task = models.ForeignKey(
        "tasks.DepartmentalTask", null=True, blank=True,
        on_delete=models.CASCADE, related_name="photos",
    )
    file_path = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "photos"
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(report__isnull=False, task__isnull=True)
                    | models.Q(report__isnull=True, task__isnull=False)
                ),
                name="photo_belongs_to_report_or_task",
            )
        ]

    def __str__(self):
        return self.file_path
