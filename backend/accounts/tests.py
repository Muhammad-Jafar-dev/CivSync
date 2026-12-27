from datetime import timedelta
from importlib import import_module
from unittest.mock import patch

from django.apps import apps
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from configuration.models import Department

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


PASSWORD = "Blue-river-4821"


class AccountsAPITestCase(APITestCase):
    """Shared helpers. The cache holds the login counter, so it is cleared before each test."""

    def setUp(self):
        cache.clear()

    def register(self, **changes):
        data = {"name": "Sana Tariq", "email": "sana@example.com", "password": PASSWORD, **changes}
        return self.client.post("/api/auth/register/", data, format="json")

    def login(self, email="sana@example.com", password=PASSWORD, **extra):
        return self.client.post("/api/auth/login/", {"email": email, "password": password}, format="json", **extra)

    def refresh(self, token):
        return self.client.post("/api/auth/refresh/", {"refresh": str(token)}, format="json")

    def me(self, token):
        return self.client.get("/api/auth/me/", HTTP_AUTHORIZATION=f"Bearer {token}")


class RegisterTests(AccountsAPITestCase):
    def test_register_returns_exactly_the_agreed_fields(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        user = User.objects.get()
        self.assertEqual(
            response.json(), {"id": user.id, "name": "Sana Tariq", "email": "sana@example.com", "role": "Citizen"}
        )
        self.assertTrue(user.check_password(PASSWORD))

    def test_requested_role_and_department_are_ignored(self):
        department = Department.objects.create(name="Sanitation")
        response = self.register(role="SystemAdministrator", department=department.id, is_active=False)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["role"], "Citizen")
        user = User.objects.get()
        self.assertEqual(user.role, User.Role.CITIZEN)
        self.assertIsNone(user.department)
        self.assertTrue(user.is_active)

    def test_email_is_trimmed_and_lowercased(self):
        response = self.register(email="  Sana@Example.COM ")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["email"], "sana@example.com")
        self.assertEqual(User.objects.get().email, "sana@example.com")

    def test_missing_fields_are_reported_by_name(self):
        response = self.client.post("/api/auth/register/", {}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), {"name", "email", "password"})

    def test_invalid_email_is_rejected(self):
        response = self.register(email="not-an-email")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), {"email"})

    def test_duplicate_email_with_different_capitals_is_rejected(self):
        self.register()
        response = self.register(email="SANA@example.com")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), {"email"})
        self.assertEqual(User.objects.count(), 1)

    def test_duplicate_at_save_gives_400(self):
        """Another request saves the same email after our check and before our save."""
        def other_request_saves_first(*args, **kwargs):
            User.objects.create_user("sana@example.com", "Other", PASSWORD)
            return validate_password(*args, **kwargs)

        with patch("accounts.services.validate_password", side_effect=other_request_saves_first):
            response = self.register()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), {"email"})
        self.assertEqual(User.objects.get().name, "Other")

    def test_weak_passwords_are_rejected(self):
        # short, common, only digits, like the email, like the name
        cases = ["Ab-4821", "password123", "8420573916", "sana.example", "sanatariq"]
        for password in cases:
            with self.subTest(password=password):
                response = self.register(password=password, email="sana.example@example.com")
                self.assertEqual(response.status_code, 400)
                self.assertEqual(set(response.json()), {"password"})
        self.assertEqual(User.objects.count(), 0)

    def test_password_like_the_name_only_is_rejected(self):
        response = self.register(password="sanatariq", email="other@example.com")
        self.assertEqual(response.status_code, 400)
        self.assertIn("similar to the name", response.json()["password"][0])

    def test_whitespace_only_password_is_rejected(self):
        for password in ("        ", " \t  \n  "):
            with self.subTest(password=password):
                response = self.register(password=password)
                self.assertEqual(response.status_code, 400)
                self.assertIn("password", response.json())
        self.assertEqual(User.objects.count(), 0)

    def test_password_spaces_are_kept(self):
        password = f" {PASSWORD} "
        self.assertEqual(self.register(password=password).status_code, 201)
        self.assertEqual(self.login(password=password).status_code, 200)
        self.assertEqual(self.login(password=PASSWORD).status_code, 401)


class LoginTests(AccountsAPITestCase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user("sana@example.com", "Sana Tariq", PASSWORD)

    def test_login_returns_both_tokens(self):
        response = self.login()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json()), {"access", "refresh"})
        self.assertEqual(self.me(response.json()["access"]).json()["id"], self.user.id)

    def test_login_ignores_capitals_and_outer_spaces_in_the_email(self):
        self.assertEqual(self.login(email=" SANA@Example.com ").status_code, 200)

    def test_wrong_details_give_401(self):
        self.assertEqual(self.login(password="Wrong-pass-77").status_code, 401)
        self.assertEqual(self.login(email="nobody@example.com").status_code, 401)

    def test_inactive_account_gives_401(self):
        User.objects.update(is_active=False)
        self.assertEqual(self.login().status_code, 401)

    def test_missing_fields_give_400(self):
        for field in ("email", "password"):
            with self.subTest(missing=field):
                data = {"email": "sana@example.com", "password": PASSWORD}
                del data[field]
                response = self.client.post("/api/auth/login/", data, format="json")
                self.assertEqual(response.status_code, 400)
                self.assertEqual(set(response.json()), {field})

    def test_body_that_is_not_an_object_gives_400(self):
        self.assertEqual(self.client.post("/api/auth/login/", ["x"], format="json").status_code, 400)

    def test_superuser_created_with_capitals_can_log_in(self):
        admin = User.objects.create_superuser(" Admin.User@Example.COM ", "Admin", PASSWORD)
        self.assertEqual(admin.email, "admin.user@example.com")
        self.assertEqual(self.login(email="Admin.User@Example.COM").status_code, 200)


class LoginLimitTests(AccountsAPITestCase):
    def setUp(self):
        super().setUp()
        User.objects.create_user("sana@example.com", "Sana Tariq", PASSWORD)
        User.objects.create_user("bilal@example.com", "Bilal Aslam", PASSWORD)

    def test_the_11th_attempt_gives_429(self):
        for _ in range(10):
            self.assertEqual(self.login(password="Wrong-pass-77").status_code, 401)
        self.assertEqual(self.login().status_code, 429)
        # The same email in another form shares the counter. A faked header does not help.
        self.assertEqual(self.login(email=" SANA@example.com ").status_code, 429)
        self.assertEqual(self.login(HTTP_X_FORWARDED_FOR="9.9.9.9").status_code, 429)
        # Another email from the same address, and the same email from another address, still work.
        self.assertEqual(self.login(email="bilal@example.com").status_code, 200)
        self.assertEqual(self.login(REMOTE_ADDR="10.0.0.9").status_code, 200)

    def test_attempts_are_allowed_again_after_a_minute(self):
        with patch("accounts.throttles.LoginRateThrottle.timer") as timer:
            timer.return_value = 1000
            for _ in range(10):
                self.login()
            self.assertEqual(self.login().status_code, 429)
            timer.return_value = 1061
            self.assertEqual(self.login().status_code, 200)


class RefreshTests(AccountsAPITestCase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user("sana@example.com", "Sana Tariq", PASSWORD)
        self.token = RefreshToken.for_user(self.user)

    def test_refresh_returns_a_working_access_token(self):
        response = self.refresh(self.token)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json()), {"access"})
        self.assertEqual(self.me(response.json()["access"]).status_code, 200)

    def test_invalid_expired_or_wrong_type_of_token_gives_401(self):
        expired = RefreshToken.for_user(self.user)
        expired.set_exp(lifetime=-timedelta(minutes=1))
        for token in ("not-a-token", expired, self.token.access_token):
            self.assertEqual(self.refresh(token).status_code, 401)

    def test_missing_token_gives_400(self):
        response = self.client.post("/api/auth/refresh/", {}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), {"refresh"})

    def test_inactive_or_deleted_account_gives_401(self):
        User.objects.update(is_active=False)
        self.assertEqual(self.refresh(self.token).status_code, 401)
        self.user.delete()
        self.assertEqual(self.refresh(self.token).status_code, 401)


class CurrentUserTests(AccountsAPITestCase):
    def test_me_for_a_citizen(self):
        user = User.objects.create_user("sana@example.com", "Sana Tariq", PASSWORD)
        response = self.me(AccessToken.for_user(user))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "id": user.id, "name": "Sana Tariq", "email": "sana@example.com", "role": "Citizen", "department": None,
        })

    def test_me_for_an_officer(self):
        department = Department.objects.create(name="Sanitation")
        user = User.objects.create_user(
            "officer@example.com", "Officer", PASSWORD, role=User.Role.DEPARTMENT_OFFICER, department=department
        )
        response = self.me(AccessToken.for_user(user))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "id": user.id, "name": "Officer", "email": "officer@example.com", "role": "DepartmentOfficer",
            "department": {"id": department.id, "name": "Sanitation"},
        })

    def test_me_without_a_valid_token_gives_401(self):
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)
        self.assertEqual(self.me("not-a-token").status_code, 401)


class UserAdminFormTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("admin@example.com", "Admin", PASSWORD)
        self.client.force_login(self.admin)

    def add_user(self, email):
        return self.client.post("/admin/accounts/user/add/", {
            "name": "Sana", "email": email, "role": "Citizen", "is_active": "on", "new_password": PASSWORD,
        })

    def test_admin_form_saves_a_lowercase_email(self):
        self.assertEqual(self.add_user(" Sana@Example.COM ").status_code, 302)
        self.assertTrue(User.objects.filter(email="sana@example.com").exists())

    def test_admin_form_rejects_a_duplicate_with_different_capitals(self):
        response = self.add_user("ADMIN@example.com")
        self.assertEqual(response.status_code, 200)
        self.assertIn("email", response.context["adminform"].form.errors)
        self.assertEqual(User.objects.count(), 1)

    def test_admin_form_can_edit_a_user_without_changing_the_email(self):
        response = self.client.post(f"/admin/accounts/user/{self.admin.pk}/change/", {
            "name": "New name", "email": "admin@example.com", "role": "SystemAdministrator", "is_active": "on",
        })
        self.assertEqual(response.status_code, 302)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.name, "New name")


class NormalizeLegacyEmailsTests(AccountsAPITestCase):
    """Migration 0002 cleans emails that were saved before the lowercase rule (DEC-026)."""

    def old_user(self, email):
        user = User(email=email, name="Old User")  # saved directly, so the email is not cleaned
        user.set_password(PASSWORD)
        user.save()
        return user

    def run_migration(self):
        migration = import_module("accounts.migrations.0002_normalize_existing_emails")
        with connection.schema_editor() as schema_editor:
            migration.normalize_existing_emails(apps, schema_editor)

    def test_old_account_keeps_its_id_and_password_and_can_log_in(self):
        user = self.old_user("Old.User@Example.COM")
        self.assertEqual(self.login(email="Old.User@Example.COM").status_code, 401)
        self.run_migration()
        self.assertEqual(User.objects.get(pk=user.pk).email, "old.user@example.com")
        response = self.login(email="Old.User@Example.COM")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.me(response.json()["access"]).json()["id"], user.pk)

    def test_two_accounts_with_the_same_email_stop_the_migration_before_any_change(self):
        emails = ["First@Example.COM", "Sana@Example.COM", "sana@example.com"]
        for email in emails:
            self.old_user(email)
        with self.assertRaisesRegex(RuntimeError, "Email normalization conflict"):
            self.run_migration()
        self.assertEqual(list(User.objects.order_by("id").values_list("email", flat=True)), emails)
