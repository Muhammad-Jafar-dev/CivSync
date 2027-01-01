"""
API layer: Incidents module (UC-07, UC-10, UC-11, UC-19, UC-21).

Serializers validate request data and shape response data.
"""
from rest_framework import serializers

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
