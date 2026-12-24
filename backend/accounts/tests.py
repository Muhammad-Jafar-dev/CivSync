from django.test import TestCase
from django.urls import reverse

from .models import User


class UserModelTests(TestCase):
    def test_password_is_stored_as_a_hash(self):
        user = User.objects.create_user("a@example.com", "A", "Secret-pass-123")
        self.assertNotEqual(user.password, "Secret-pass-123")
        self.assertTrue(user.check_password("Secret-pass-123"))

    def test_new_users_are_citizens(self):
        user = User.objects.create_user("a@example.com", "A", "Secret-pass-123")
        self.assertEqual(user.role, User.Role.CITIZEN)
        self.assertFalse(user.is_staff)

    def test_only_administrators_can_use_the_admin_site(self):
        admin = User.objects.create_superuser("admin@example.com", "Admin", "Secret-pass-123")
        citizen = User.objects.create_user("c@example.com", "C", "Secret-pass-123")
        self.client.force_login(citizen)
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        self.client.force_login(admin)
        self.assertEqual(self.client.get("/admin/").status_code, 200)


class HealthEndpointTests(TestCase):
    def test_health_check_needs_no_login(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")


class RolePermissionTests(TestCase):
    def test_role_permission_accepts_only_its_role(self):
        from types import SimpleNamespace

        from .permissions import IsCitizen, IsDepartmentOfficer

        citizen = User.objects.create_user("c2@example.com", "C", "Secret-pass-123")
        request = SimpleNamespace(user=citizen)
        self.assertTrue(IsCitizen().has_permission(request, None))
        self.assertFalse(IsDepartmentOfficer().has_permission(request, None))
