"""
API layer: Incidents module (UC-07, UC-10, UC-11, UC-19, UC-21).

Role checks come from accounts.permissions. Object-level checks for this
module (who may see or change which record) are added here.
"""
from rest_framework.permissions import BasePermission


class IsLinkedCitizen(BasePermission):
    """UC-07: only a citizen with a report on the incident may answer (NFR-02)."""

    def has_object_permission(self, request, view, incident):
        return incident.reports.filter(citizen=request.user).exists()
