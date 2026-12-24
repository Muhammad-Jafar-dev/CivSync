"""Data access layer. Incidents module: the real-world problem shared by related reports, and its status history."""
from django.conf import settings
from django.db import models


class Incident(models.Model):
    class Status(models.TextChoices):
        OPEN = "Open"
        IN_PROGRESS = "InProgress"
        RESOLVED = "Resolved"
        REOPENED = "Reopened"
        CLOSED = "Closed"
        MERGED = "Merged"

    category = models.ForeignKey(
        "configuration.Category", on_delete=models.PROTECT, related_name="incidents"
    )
    merged_into = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="merged_incidents"
    )
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "incidents"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["category", "status"]),
            models.Index(fields=["latitude", "longitude"]),
        ]

    def __str__(self):
        return f"Incident {self.id} ({self.status})"

    @property
    def supporter_count(self):
        """Derived value: the number of linked reports (not stored)."""
        return self.reports.count()


class StatusHistory(models.Model):
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name="history")
    report = models.ForeignKey(
        "reports.Report", null=True, blank=True, on_delete=models.SET_NULL, related_name="history"
    )
    task = models.ForeignKey(
        "tasks.DepartmentalTask", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="history",
    )
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    from_status = models.CharField(max_length=30, null=True, blank=True)
    to_status = models.CharField(max_length=30)
    note = models.TextField(null=True, blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "status_history"
        ordering = ["changed_at"]
        verbose_name_plural = "status history"

    def __str__(self):
        return f"{self.from_status} -> {self.to_status}"
