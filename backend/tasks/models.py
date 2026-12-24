"""Data access layer. Tasks module: the work of one department on one incident, and requests for more departments."""
from django.conf import settings
from django.db import models


class DepartmentalTask(models.Model):
    class Status(models.TextChoices):
        ASSIGNED = "Assigned"
        ACCEPTED = "Accepted"
        IN_PROGRESS = "InProgress"
        RESOLVED = "Resolved"
        REOPENED = "Reopened"
        CANCELLED = "Cancelled"

    incident = models.ForeignKey(
        "incidents.Incident", on_delete=models.CASCADE, related_name="tasks"
    )
    department = models.ForeignKey(
        "configuration.Department", on_delete=models.PROTECT, related_name="tasks"
    )
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.ASSIGNED)
    field_staff_name = models.CharField(max_length=100, null=True, blank=True)
    work_note = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "departmental_tasks"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["department", "status"])]

    def __str__(self):
        return f"Task {self.id} for {self.department} ({self.status})"


class DepartmentRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "Pending"
        APPROVED = "Approved"
        REJECTED = "Rejected"

    incident = models.ForeignKey(
        "incidents.Incident", on_delete=models.CASCADE, related_name="department_requests"
    )
    department = models.ForeignKey("configuration.Department", on_delete=models.PROTECT)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    reason = models.TextField()
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "department_requests"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Request for {self.department} ({self.status})"
