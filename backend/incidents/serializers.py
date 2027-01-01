"""
API layer: Incidents module (UC-07, UC-10, UC-11, UC-19, UC-21).

Serializers validate request data and shape response data.
"""
from rest_framework import serializers
from rest_framework.fields import empty

from .models import StatusHistory


class HistoryEntrySerializer(serializers.ModelSerializer):
    """One status history entry (docs/api.md). It never returns who made the change (NFR-02)."""

    entity = serializers.SerializerMethodField()
    department = serializers.SerializerMethodField()

    class Meta:
        model = StatusHistory
        fields = ("entity", "department", "from_status", "to_status", "note", "changed_at")
        read_only_fields = fields

    def get_entity(self, entry):
        if entry.report_id:
            return "Report"
        return "Task" if entry.task_id else "Incident"

    def get_department(self, entry):
        return entry.task.department.name if entry.task_id else None


class RequiredBooleanField(serializers.BooleanField):
    # A normal BooleanField reads a missing field in form data as false, which would reopen the incident.
    default_empty_html = empty


class RespondSerializer(serializers.Serializer):
    """UC-07: the citizen's answer, Solved (true) or Still unresolved (false)."""

    resolved = RequiredBooleanField()


class RespondResultSerializer(serializers.Serializer):
    """UC-07: the new statuses, read from the citizen's report (docs/api.md)."""

    incident_status = serializers.CharField(source="incident.status", read_only=True)
    report_status = serializers.CharField(source="status", read_only=True)
