"""
API layer: Reports module (UC-04 to UC-06).

Serializers validate request data and shape response data.
"""
from rest_framework import serializers

from configuration.models import Category
from incidents.models import Incident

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
