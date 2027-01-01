"""
API layer: Reports module (UC-04 to UC-06).

Role checks come from accounts.permissions. Object-level checks for this
module (who may see or change which record) are added here.
"""
from rest_framework.permissions import BasePermission


class IsReportOwner(BasePermission):
    """A citizen sees only their own reports (NFR-02)."""

    def has_object_permission(self, request, view, report):
        return report.citizen_id == request.user.id
