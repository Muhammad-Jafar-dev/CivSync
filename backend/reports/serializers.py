"""
API layer: Reports module (UC-04 to UC-06).

Serializers validate request data and shape response data.
"""
from rest_framework import serializers

from configuration.models import Category
from incidents.models import Incident
from incidents.serializers import HistoryEntrySerializer
from incidents.services import can_respond, get_citizen_history
from tasks.models import DepartmentalTask

from .models import Report


class SubmitReportSerializer(serializers.Serializer):
    """UC-04: the four fields a citizen sends. Any other field is ignored."""

    category = serializers.PrimaryKeyRelatedField(queryset=Category.objects.filter(is_active=True))
    description = serializers.CharField(min_length=10, max_length=1000)  # outer spaces are removed first
    latitude = serializers.FloatField(min_value=-90, max_value=90)
    longitude = serializers.FloatField(min_value=-180, max_value=180)


class IncidentSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Incident
        fields = ("id", "status")
        read_only_fields = fields


class SubmittedReportSerializer(serializers.ModelSerializer):
    """UC-04: the answer after a report is submitted (docs/api.md)."""

    category = serializers.CharField(source="incident.category.name", read_only=True)
    incident = IncidentSummarySerializer(read_only=True)
    departments = serializers.SerializerMethodField()

    class Meta:
        model = Report
        fields = (
            "id", "reference_number", "category", "status", "submitted_at", "incident", "departments",
        )
        read_only_fields = fields

    def get_departments(self, report):
        return [task.department.name for task in report.incident.tasks.select_related("department")]


class ReportListSerializer(serializers.ModelSerializer):
    """UC-06: one item of the citizen's report list (docs/api.md)."""

    category = serializers.CharField(source="incident.category.name", read_only=True)
    incident_status = serializers.CharField(source="incident.status", read_only=True)

    class Meta:
        model = Report
        fields = ("id", "reference_number", "category", "status", "incident_status", "submitted_at")
        read_only_fields = fields


class TaskSummarySerializer(serializers.ModelSerializer):
    """What a citizen sees of a task. The field staff name is never returned (NFR-02)."""

    department = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = DepartmentalTask
        fields = ("department", "status", "work_note")
        read_only_fields = fields


class ReportDetailSerializer(serializers.ModelSerializer):
    """UC-06: the full report for the citizen who submitted it (docs/api.md)."""

    category = serializers.CharField(source="incident.category.name", read_only=True)
    latitude = serializers.FloatField(read_only=True)
    longitude = serializers.FloatField(read_only=True)
    incident = IncidentSummarySerializer(read_only=True)
    tasks = serializers.SerializerMethodField()
    can_respond = serializers.SerializerMethodField()
    history = serializers.SerializerMethodField()

    class Meta:
        model = Report
        fields = (
            "id", "reference_number", "category", "description", "latitude", "longitude", "status",
            "submitted_at", "incident", "tasks", "is_confirmed", "can_respond", "history",
        )
        read_only_fields = fields

    def get_tasks(self, report):
        tasks = report.incident.tasks.select_related("department").order_by("id")
        return TaskSummarySerializer(tasks, many=True).data

    def get_can_respond(self, report):
        return can_respond(report)

    def get_history(self, report):
        return HistoryEntrySerializer(get_citizen_history(report), many=True).data
