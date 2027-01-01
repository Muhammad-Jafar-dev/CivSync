"""
API layer: Tasks module (UC-08, UC-09, UC-12, UC-13, UC-20).

Serializers validate request data and shape response data.
"""
from rest_framework import serializers

from .models import DepartmentalTask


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
