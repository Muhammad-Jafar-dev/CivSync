"""
API layer: Accounts module (UC-01 to UC-03).

Role checks used by every module (Flat RBAC, NFR-02). A request without a
valid token is rejected with 401 before these checks run. A wrong role gets 403.
"""
from rest_framework.permissions import BasePermission

from .models import User


class HasRole(BasePermission):
    role = None

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == self.role)


class IsCitizen(HasRole):
    role = User.Role.CITIZEN


class IsDepartmentOfficer(HasRole):
    role = User.Role.DEPARTMENT_OFFICER


class IsSystemAdministrator(HasRole):
    role = User.Role.SYSTEM_ADMINISTRATOR
