"""
API layer: Tasks module (UC-08, UC-09, UC-12, UC-13, UC-20).

Serializers validate request data and shape response data.
"""
from rest_framework import serializers

from incidents.serializers import HistoryEntrySerializer

from .models import DepartmentalTask
from .services import get_officer_history, get_other_departments


class TaskListSerializer(serializers.ModelSerializer):
    """UC-08: one item of the department task list (docs/api.md)."""

    category = serializers.CharField(source="incident.category.name", read_only=True)
    latitude = serializers.FloatField(source="incident.latitude", read_only=True)
    longitude = serializers.FloatField(source="incident.longitude", read_only=True)
    incident_status = serializers.CharField(source="incident.status", read_only=True)
    report_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = DepartmentalTask
        fields = (
            "id", "status", "category", "latitude", "longitude",
            "incident_status", "report_count", "created_at",
        )
        read_only_fields = fields


class TaskIncidentSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    status = serializers.CharField()


class TaskReportSerializer(serializers.Serializer):
    reference_number = serializers.CharField()
    description = serializers.CharField()
    submitted_at = serializers.DateTimeField()


class OtherDepartmentSerializer(serializers.Serializer):
    department = serializers.CharField(source="department.name")
    status = serializers.CharField()


class TaskDetailSerializer(serializers.ModelSerializer):
    """UC-08: only the approved summaries, without citizen identities or history actors."""

    department = serializers.CharField(source="department.name", read_only=True)
    category = serializers.CharField(source="incident.category.name", read_only=True)
    latitude = serializers.FloatField(source="incident.latitude", read_only=True)
    longitude = serializers.FloatField(source="incident.longitude", read_only=True)
    incident = TaskIncidentSerializer(read_only=True)
    reports = TaskReportSerializer(source="incident.reports", many=True, read_only=True)
    other_departments = serializers.SerializerMethodField()
    history = serializers.SerializerMethodField()

    class Meta:
        model = DepartmentalTask
        fields = (
            "id", "status", "department", "category", "latitude", "longitude",
            "field_staff_name", "work_note", "created_at", "incident", "reports",
            "other_departments", "history",
        )
        read_only_fields = fields

    def get_other_departments(self, task):
        return OtherDepartmentSerializer(get_other_departments(task), many=True).data

    def get_history(self, task):
        return HistoryEntrySerializer(get_officer_history(task.incident), many=True).data


class AcceptTaskSerializer(serializers.Serializer):
    """Accept takes no fields. Require an object if a JSON body is supplied."""


class StartTaskSerializer(serializers.Serializer):
    field_staff_name = serializers.CharField(required=False, allow_blank=True, max_length=100)
    note = serializers.CharField(required=False, allow_blank=True, max_length=1000)


class ResolveTaskSerializer(serializers.Serializer):
    work_note = serializers.CharField(max_length=1000)
