"""T-09: JWT and record isolation checks across the MVP APIs (NFR-02)."""
import re
from datetime import timedelta
from secrets import token_urlsafe
from types import SimpleNamespace

from django.urls import URLResolver, get_resolver
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from configuration.models import Category, Department
from incidents.models import Incident, StatusHistory
from incidents.services import record_status_change
from reports.models import Report
from tasks.models import DepartmentalTask

from .models import User
from .permissions import IsSystemAdministrator


class PermissionCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.roads = Department.objects.create(name="Roads")
        cls.water = Department.objects.create(name="Water")
        cls.category = Category.objects.create(name="Drainage", description="Blocked drain")
        cls.owner = User.objects.create_user("owner@example.com", "Owner Alpha")
        cls.other = User.objects.create_user("other@example.com", "Neighbor Beta")
        cls.officer = cls.make_officer("alpha", cls.roads)
        cls.foreign = cls.make_officer("beta", cls.water)
        cls.admin = User.objects.create_superuser("admin@example.com", "Admin Gamma")
        cls.incident, cls.report, cls.task = cls.make_case(cls.owner, cls.roads)
        cls.second, cls.other_report, cls.other_task = cls.make_case(cls.other, cls.water)
        cls.detail = f"/api/tasks/{cls.task.pk}/"
        cls.report_url = f"/api/reports/{cls.report.pk}/"
        cls.answer = f"/api/incidents/{cls.incident.pk}/respond/"
        cls.submission = dict(category=cls.category.pk, description="Drain blocked outside the library",
                              latitude=33.61, longitude=73.01)

    @staticmethod
    def make_officer(name, department):
        return User.objects.create_user(
            f"{name}@example.com", f"Officer {name}", role=User.Role.DEPARTMENT_OFFICER,
            department=department,
        )

    @classmethod
    def make_case(cls, citizen, department):
        point = dict(latitude="33.610000", longitude="73.010000")
        incident = Incident.objects.create(category=cls.category, **point)
        report = Report.objects.create(
            citizen=citizen, incident=incident, description=f"Private drain location {citizen.pk}",
            status=Report.Status.LINKED_TO_INCIDENT, **point,
        )
        task = DepartmentalTask.objects.create(department=department, incident=incident)
        return incident, report, task

    def login_as(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")

    def snapshot(self):
        return [list(model.objects.order_by("pk").values()) for model in (
            Report, Incident, DepartmentalTask, StatusHistory,
        )]

    def denied(self, url, status, body=None):
        before = self.snapshot()
        if body is None:
            response = self.client.get(url)
        elif isinstance(body, bytes):
            response = self.client.post(url, body, content_type="application/json")
        else:
            response = self.client.post(url, body, format="json")
        self.assertEqual(response.status_code, status)
        self.assertIn("detail", response.json())
        if status == 403:
            self.assertEqual(set(response.json()), {"detail"})
        for value in (self.report.description, self.report.reference_number, self.other_report.description,
                      self.owner.name, self.owner.email, self.officer.name, "Private crew", "Prior repairs"):
            self.assertNotIn(value, response.content.decode())
        self.assertEqual(self.snapshot(), before)

    def set_stage(self, task_status, incident_status):
        DepartmentalTask.objects.filter(pk=self.task.pk).update(status=task_status)
        Incident.objects.filter(pk=self.incident.pk).update(status=incident_status)

    def actions(self):
        task, incident = DepartmentalTask.Status, Incident.Status
        return (
            ("accept", task.ASSIGNED, incident.OPEN, {}),
            ("start", task.ACCEPTED, incident.IN_PROGRESS, {"field_staff_name": "Crew A"}),
            ("start", task.REOPENED, incident.REOPENED, {"note": "Inspection resumed"}),
            ("resolve", task.IN_PROGRESS, incident.IN_PROGRESS, {"work_note": "Drain cleared"}),
        )


class AuthenticationPermissionTests(PermissionCase):
    def test_rejected_tokens(self):
        # Keep a valid target user for each route. Deleted token subjects own no protected rows.
        deleted = self.make_officer("removed", self.roads)
        removed_token = str(AccessToken.for_user(deleted))
        deleted.delete()
        disabled = self.make_officer("disabled", self.roads)
        inactive_token = str(AccessToken.for_user(disabled))
        User.objects.filter(pk=disabled.pk).update(is_active=False)
        routes = [
            (self.owner, "/api/auth/me/", None),
            (self.owner, "/api/configuration/categories/", None),
            (self.owner, "/api/reports/", None),
            (self.owner, self.report_url, None),
            (self.owner, "/api/reports/", self.submission),
            (self.officer, "/api/tasks/", None),
            (self.officer, self.detail, None),
        ]
        for user, url, body in routes:
            self.check_tokens(user, url, body)
        for action, stage, incident, body in self.actions():
            self.set_stage(stage, incident)
            self.check_tokens(self.officer, self.detail + action + "/", body)
        self.set_stage(DepartmentalTask.Status.RESOLVED, Incident.Status.RESOLVED)
        self.check_tokens(self.owner, self.answer, {"resolved": True})
        for token in (inactive_token, removed_token):
            self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
            self.denied("/api/auth/me/", 401)
            self.denied("/api/tasks/", 401)
            self.set_stage(DepartmentalTask.Status.ASSIGNED, Incident.Status.OPEN)
            self.denied(self.detail + "accept/", 401, {})

    def check_tokens(self, user, url, body):
        token = AccessToken.for_user(user)
        payload, signature = str(token).rsplit(".", 1)
        changed = ("A" if signature[0] != "A" else "B") + signature[1:]
        headers = {
            "bad header": "Bearer",
            "changed signature": f"Bearer {payload}.{changed}",
            "wrong type": f"Bearer {RefreshToken.for_user(user)}",
        }
        if url.startswith(("/api/reports/", "/api/incidents/")) or url in ("/api/auth/me/", "/api/tasks/"):
            token.set_exp(lifetime=-timedelta(minutes=5))
            headers["expired"] = f"Bearer {token}"
        for case, header in headers.items():
            with self.subTest(url=url, case=case):
                self.client.credentials(HTTP_AUTHORIZATION=header)
                self.denied(url, 401, body)

    def test_registration_cannot_grant_admin_flags(self):
        secret = token_urlsafe(24)
        response = self.client.post("/api/auth/register/", {
            "name": "New Resident", "email": "new@example.com", "password": secret,
            "is_staff": True, "is_superuser": True,
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertNotIn(secret, response.content.decode())
        user = User.objects.get(pk=response.json()["id"])
        self.assertEqual(user.role, User.Role.CITIZEN)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_admin_profile(self):
        self.login_as(self.admin)
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), dict(id=self.admin.pk, name=self.admin.name,
                                               email=self.admin.email, role=self.admin.role, department=None))


class RolePermissionTests(PermissionCase):
    def test_current_role_controls_existing_token(self):
        self.login_as(self.officer)
        self.assertEqual(self.client.get(self.detail).status_code, 200)
        User.objects.filter(pk=self.officer.pk).update(role=User.Role.CITIZEN)
        self.denied(self.detail, 403)
        self.denied(self.detail + "accept/", 403, {})
        self.login_as(self.owner)
        self.assertEqual(self.client.get(self.report_url).status_code, 200)
        User.objects.filter(pk=self.owner.pk).update(role=User.Role.SYSTEM_ADMINISTRATOR)
        self.denied(self.report_url, 403)
        self.denied("/api/reports/", 403, self.submission)
        self.set_stage(DepartmentalTask.Status.RESOLVED, Incident.Status.RESOLVED)
        self.denied(self.answer, 403, {"resolved": False})

    def test_officer_cannot_use_admin(self):
        self.client.force_login(self.officer)
        self.assertRedirects(self.client.get("/admin/"), "/admin/login/?next=/admin/")

    def test_permissions_before_parsing(self):
        cases = [("/api/reports/", self.officer), (self.answer, self.other)]
        for url, user in cases:
            if url == self.answer:
                self.set_stage(DepartmentalTask.Status.RESOLVED, Incident.Status.RESOLVED)
            self.check_invalid_bodies(url, user)
        for action, stage, incident, _ in self.actions():
            self.set_stage(stage, incident)
            self.check_invalid_bodies(self.detail + action + "/", self.foreign)

    def check_invalid_bodies(self, url, user):
        for body in (b'{"invalid":', ["wrong shape"]):
            with self.subTest(url=url, body=body):
                self.client.credentials()
                self.denied(url, 401, body)
                self.login_as(user)
                self.denied(url, 403, body)

    def test_wrong_roles_with_valid_action_data(self):
        no_department = self.make_officer("unassigned", None)
        for action, stage, incident, body in self.actions():
            self.set_stage(stage, incident)
            for user in (self.owner, self.admin, no_department):
                with self.subTest(stage=stage, user=user.pk):
                    self.login_as(user)
                    self.denied(self.detail + action + "/", 403, body)

    def test_denied_submission_preserves_existing_records(self):
        for user in (None, self.officer, self.admin):
            with self.subTest(user=user):
                if user:
                    self.login_as(user)
                self.denied("/api/reports/", 403 if user else 401, self.submission)


class PaginatedIsolationCase(PermissionCase):
    def check_pages(self, user, url, expected, overrides):
        self.login_as(user)
        found = []
        for page in range(1, 3):
            response = self.client.get(url, dict(overrides, page=page))
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data["count"], len(expected))
            self.assertEqual(len(data["results"]), 20 if page == 1 else 1)
            found.extend(row["id"] for row in data["results"])
        self.assertCountEqual(found, expected)


class DepartmentIsolationTests(PaginatedIsolationCase):
    def test_reassignment_with_same_token(self):
        self.login_as(self.officer)
        self.assertEqual(self.client.get(self.detail).status_code, 200)
        User.objects.filter(pk=self.officer.pk).update(department=self.water)
        self.denied(self.detail, 403)
        self.denied(self.detail + "accept/", 403, {})
        data = self.client.get("/api/tasks/").json()
        self.assertEqual([row["id"] for row in data["results"]], [self.other_task.pk])
        self.assertEqual(self.client.get(f"/api/tasks/{self.other_task.pk}/").status_code, 200)

    def test_peer_can_open_and_accept(self):
        self.login_as(self.make_officer("peer", self.roads))
        self.assertEqual(self.client.get(self.detail).status_code, 200)
        self.assertEqual(self.client.post(self.detail + "accept/", {}, format="json").status_code, 200)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, DepartmentalTask.Status.ACCEPTED)

    def test_foreign_actions_even_with_overrides(self):
        self.login_as(self.foreign)
        self.task.field_staff_name = "Private crew"
        self.task.work_note = "Prior repairs"
        self.task.save()
        record_status_change(self.incident, self.officer, None, self.task.status, task=self.task)
        for action, stage, incident, body in self.actions():
            self.set_stage(stage, incident)
            forged = dict(body, department=self.water.pk, department_id=self.water.pk,
                          task=self.other_task.pk, status=DepartmentalTask.Status.RESOLVED)
            with self.subTest(stage=stage):
                url = self.detail + action + "/"
                self.denied(url, 403, body)
                self.denied(url + f"?department_id={self.roads.pk}", 403, forged)

    def test_department_pages_with_mixed_tasks(self):
        roads, water = [self.task.pk], [self.other_task.pk]
        for _ in range(20):
            roads.append(self.make_case(self.owner, self.roads)[2].pk)
            water.append(self.make_case(self.other, self.water)[2].pk)
        self.check_pages(self.officer, "/api/tasks/", roads, {"department_id": self.water.pk})
        self.check_pages(self.foreign, "/api/tasks/", water, {"department": self.roads.pk})


class CitizenIsolationTests(PaginatedIsolationCase):
    def test_owner_pages_ignore_forged_filters(self):
        own, other = [self.report.pk], [self.other_report.pk]
        for _ in range(20):
            own.append(self.make_case(self.owner, self.roads)[1].pk)
            other.append(self.make_case(self.other, self.water)[1].pk)
        for user, target, expected in ((self.owner, self.other, own), (self.other, self.owner, other)):
            with self.subTest(user=user.pk):
                self.check_pages(user, "/api/reports/", expected, {
                    "citizen": target.pk, "citizen_id": target.pk, "owner": target.pk,
                })

    def test_foreign_response_preserves_prior_confirmation(self):
        self.set_stage(DepartmentalTask.Status.RESOLVED, Incident.Status.RESOLVED)
        neighbor = User.objects.create_user("linked@example.com", "Linked Citizen")
        Report.objects.create(citizen=neighbor, incident=self.incident, description="Nearby drain",
                              latitude=self.report.latitude, longitude=self.report.longitude,
                              status=Report.Status.LINKED_TO_INCIDENT, is_confirmed=True)
        self.login_as(self.other)
        for resolved in (True, False):
            self.denied(self.answer, 403, {"resolved": resolved, "citizen": self.owner.pk})


class ResponsePrivacyTests(PermissionCase):
    def test_shared_incident_and_action_responses(self):
        Report.objects.filter(pk=self.other_report.pk).update(incident=self.incident)
        self.other_task.incident = self.incident
        self.other_task.field_staff_name = "Private crew"
        self.other_task.status = DepartmentalTask.Status.IN_PROGRESS
        self.other_task.save()
        record_status_change(self.incident, self.foreign, DepartmentalTask.Status.ACCEPTED,
                             self.other_task.status, task=self.other_task, note="Second team dispatched")
        self.login_as(self.officer)
        self.denied(f"/api/tasks/{self.other_task.pk}/", 403)
        self.check_task(self.client.get(self.detail), None)
        for action, body, staff in (
            ("accept", {}, None),
            ("start", {"field_staff_name": "Local crew"}, "Local crew"),
            ("resolve", {"work_note": "Repairs finished"}, "Local crew"),
        ):
            response = self.client.post(self.detail + action + "/", body, format="json")
            self.check_task(response, staff)

        self.login_as(self.owner)
        response = self.client.get(self.report_url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data["tasks"]), 2)
        for task in data["tasks"]:
            self.assertEqual(set(task), {"department", "status", "work_note"})
        self.check_history(data)
        for value in ("Private crew", "Local crew", self.other.name, self.other.email,
                      self.other_report.description, self.other_report.reference_number):
            self.assertNotIn(value, response.content.decode())

    def check_task(self, response, staff):
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(set(data), {
            "id", "status", "department", "category", "latitude", "longitude", "field_staff_name",
            "work_note", "created_at", "incident", "reports", "other_departments", "history",
        })
        self.assertEqual(data["field_staff_name"], staff)
        self.assertEqual(set(data["incident"]), {"id", "status"})
        self.assertEqual(data["other_departments"], [
            {"department": self.water.name, "status": self.other_task.status},
        ])
        self.assertCountEqual([r["reference_number"] for r in data["reports"]],
                              [self.report.reference_number, self.other_report.reference_number])
        for report in data["reports"]:
            self.assertEqual(set(report), {"reference_number", "description", "submitted_at"})
        self.check_history(data)
        for value in ("Private crew", self.owner.name, self.owner.email, self.other.name,
                      self.other.email, self.owner.password, self.other.password):
            self.assertNotIn(value, response.content.decode())

    def check_history(self, data):
        self.assertIn("Second team dispatched", [entry["note"] for entry in data["history"]])
        for entry in data["history"]:
            self.assertEqual(set(entry), {"entity", "department", "from_status", "to_status",
                                          "note", "changed_at"})
        for actor in (self.officer, self.foreign):
            self.assertNotIn(actor.name, str(data))
            self.assertNotIn(actor.email, str(data))


class PermissionRegressionTests(PermissionCase):
    def test_public_health_exact_response(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "service": "CivSync API"})

    def test_disabled_citizen_loses_read_and_write_access(self):
        self.login_as(self.owner)
        User.objects.filter(pk=self.owner.pk).update(is_active=False)
        self.denied("/api/reports/", 401)
        self.denied(self.report_url, 401)
        self.denied("/api/reports/", 401, self.submission)
        self.set_stage(DepartmentalTask.Status.RESOLVED, Incident.Status.RESOLVED)
        self.denied(self.answer, 401, {"resolved": False})

    def test_deleted_user_token_on_remaining_routes(self):
        user = User.objects.create_user("deleted@example.com", "Former Resident")
        self.login_as(user)
        user.delete()
        for url in ("/api/configuration/categories/", "/api/reports/", self.report_url, self.detail):
            self.denied(url, 401)
        self.denied("/api/reports/", 401, self.submission)
        for action, stage, incident, body in self.actions()[1:]:
            self.set_stage(stage, incident)
            self.denied(self.detail + action + "/", 401, body)
        self.set_stage(DepartmentalTask.Status.RESOLVED, Incident.Status.RESOLVED)
        self.denied(self.answer, 401, {"resolved": True})

    def test_missing_token_for_valid_action_states(self):
        for action, stage, incident, body in self.actions()[1:]:
            self.set_stage(stage, incident)
            self.denied(self.detail + action + "/", 401, body)

    def test_profile_is_read_only(self):
        self.login_as(self.owner)
        before = User.objects.filter(pk=self.owner.pk).values().get()
        for method in ("post", "put", "patch", "delete"):
            response = getattr(self.client, method)("/api/auth/me/", {"role": self.admin.role}, format="json")
            self.assertEqual(response.status_code, 405)
            self.assertEqual(User.objects.filter(pk=self.owner.pk).values().get(), before)


def api_routes(patterns=None, prefix=""):
    """Return (name, address) of every API route, with 1 in place of each id."""
    if patterns is None:
        patterns = get_resolver().url_patterns
    routes = []
    for item in patterns:
        path = prefix + str(item.pattern)
        if path.startswith("admin/"):
            continue
        if isinstance(item, URLResolver):
            routes += api_routes(item.url_patterns, path)
        else:
            routes.append((item.name, "/" + re.sub(r"<[^>]+>", "1", path)))
    return routes


class EveryRouteTests(PermissionCase):
    """A new address is checked automatically. A new public address must be added here on purpose."""

    PUBLIC = {"health", "auth-register", "auth-login", "auth-refresh"}

    def test_only_the_agreed_routes_are_public(self):
        routes = api_routes()
        self.assertLessEqual(self.PUBLIC, {name for name, _ in routes})
        expired = AccessToken.for_user(self.owner)
        expired.set_exp(lifetime=-timedelta(minutes=5))
        headers = {
            "no token": {},
            "invalid": {"HTTP_AUTHORIZATION": "Bearer not-a-token"},
            "expired": {"HTTP_AUTHORIZATION": f"Bearer {expired}"},
            "refresh token": {"HTTP_AUTHORIZATION": f"Bearer {RefreshToken.for_user(self.owner)}"},
        }
        before = self.snapshot()
        for name, url in routes:
            if name in self.PUBLIC:
                continue
            for case, header in headers.items():
                for method in ("get", "post", "put", "patch", "delete"):
                    with self.subTest(url=url, case=case, method=method):
                        self.client.credentials(**header)
                        response = getattr(self.client, method)(url)
                        self.assertEqual(response.status_code, 401)
                        self.assertEqual(response.json().keys() - {"code", "messages"}, {"detail"})
        self.assertEqual(self.snapshot(), before)


class SystemAdministratorPermissionTests(PermissionCase):
    def test_system_administrator_permission(self):
        for user, allowed in ((self.owner, False), (self.officer, False), (self.admin, True)):
            with self.subTest(user=user.role):
                request = SimpleNamespace(user=user)
                self.assertIs(IsSystemAdministrator().has_permission(request, None), allowed)
