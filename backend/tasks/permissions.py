"""
API layer: Tasks module (UC-08, UC-09, UC-12, UC-13, UC-20).

Role checks come from accounts.permissions. Object-level checks for this
module (who may see or change which record) are added here.
"""
from rest_framework.permissions import BasePermission


class IsTaskDepartment(BasePermission):
    """NFR-02: an officer must have a department and own the task."""

    def has_permission(self, request, view):
        return request.user.department_id is not None

    def has_object_permission(self, request, view, task):
        return task.department_id == request.user.department_id
