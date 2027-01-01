"""Tests: Tasks module (UC-08, UC-09, UC-12, UC-13, UC-20)."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import patch

from django.db import connection, connections
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.exceptions import PermissionDenied
from rest_framework.test import APIClient, APITestCase, APITransactionTestCase
from rest_framework_simplejwt.tokens import AccessToken

from accounts.models import User
from configuration.models import Category, Department
from incidents.models import Incident, StatusHistory
from incidents.services import record_status_change
from reports.models import Report

from . import services
from .models import DepartmentalTask


class TaskListTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.department = Department.objects.create(name="Roads")
        cls.other = Department.objects.create(name="Lighting")
        cls.officer = User.objects.create_user(
            "officer@example.com", "Officer", role=User.Role.DEPARTMENT_OFFICER,
            department=cls.department,
        )
        cls.citizen = User.objects.create_user("citizen@example.com", "Citizen")
        cls.category = Category.objects.create(name="Streetlights", description="Lighting faults")
        cls.incident = Incident.objects.create(
            category=cls.category, latitude="33.613900", longitude="72.967000",
            status=Incident.Status.IN_PROGRESS,
        )

    def setUp(self):
        self.url = reverse("task-list")
        self.authenticate(self.officer)

    def authenticate(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")

    def make_task(self, status=DepartmentalTask.Status.ASSIGNED):
        return DepartmentalTask.objects.create(
            department=self.department, incident=self.incident, status=status,
        )

    def test_missing_and_invalid_token(self):
        self.client.credentials()
        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer invalid")
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def test_wrong_roles(self):
        admin = User.objects.create_user(
            "admin@example.com", "Admin", role=User.Role.SYSTEM_ADMINISTRATOR,
        )
        for user in (self.citizen, admin):
            with self.subTest(role=user.role):
                self.authenticate(user)
                self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_officer_without_department(self):
        self.officer.department = None
        self.officer.save()
        response = self.client.get(self.url, {"department_id": self.department.id})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(set(response.json()), {"detail"})

    def test_department_isolation_and_all_statuses(self):
        ids = [self.make_task(status).id for status in DepartmentalTask.Status.values]
        DepartmentalTask.objects.create(department=self.other, incident=self.incident)
        for params in ({}, {"department": self.other.id, "department_id": self.other.id}):
            with self.subTest(params=params):
                data = self.client.get(self.url, params).json()
                self.assertEqual(data["count"], len(ids))
                self.assertCountEqual([row["id"] for row in data["results"]], ids)

    def test_contract_and_incident_report_counts(self):
        task = self.make_task()
        other_incident = Incident.objects.create(
            category=self.category, latitude="33.6", longitude="72.9",
        )
        second = DepartmentalTask.objects.create(department=self.department, incident=other_incident)
        for incident in (self.incident, self.incident, other_incident):
            Report.objects.create(
                incident=incident, citizen=self.citizen, description="Broken light",
                latitude="33.6", longitude="72.9", status=Report.Status.LINKED_TO_INCIDENT,
            )
        response = self.client.get(self.url, {"page": 1})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(set(data), {"count", "next", "previous", "results"})
        rows = {row["id"]: row for row in data["results"]}
        self.assertEqual(rows[second.id]["report_count"], 1)
        row = rows[task.id]
        self.assertEqual(parse_datetime(row.pop("created_at")), task.created_at)
        self.assertEqual(row, {
            "id": task.id, "status": task.status, "category": self.category.name,
            "latitude": 33.6139, "longitude": 72.967,
            "incident_status": self.incident.status, "report_count": 2,
        })

    def test_empty_department(self):
        DepartmentalTask.objects.create(department=self.other, incident=self.incident)
        self.assertEqual(self.client.get(self.url).json(), {
            "count": 0, "next": None, "previous": None, "results": [],
        })

    def test_pagination_and_tie_break_across_pages(self):
        ids = [self.make_task().id for _ in range(21)]
        now = timezone.now()
        DepartmentalTask.objects.update(created_at=now)
        DepartmentalTask.objects.filter(pk=ids[0]).update(created_at=now + timedelta(days=1))
        first = self.client.get(self.url, {"page": 1, "page_size": 1}).json()
        second = self.client.get(self.url, {"page": 2, "page_size": 1}).json()
        self.assertEqual(first["count"], 21)
        self.assertIsNone(first["previous"])
        self.assertIn("page=2", first["next"])
        self.assertIsNotNone(second["previous"])
        self.assertIsNone(second["next"])
        self.assertEqual([r["id"] for r in first["results"]], [ids[0]] + ids[:1:-1])
        self.assertEqual([r["id"] for r in second["results"]], [ids[1]])
        self.assertEqual(second["results"][0]["report_count"], 0)

    def add_tasks_with_own_incident(self, number):
        for _ in range(number):
            incident = Incident.objects.create(
                category=self.category, latitude="33.6", longitude="72.9",
            )
            Report.objects.create(
                incident=incident, citizen=self.citizen, description="Broken light",
                latitude="33.6", longitude="72.9", status=Report.Status.LINKED_TO_INCIDENT,
            )
            DepartmentalTask.objects.create(department=self.department, incident=incident)

    def test_query_count_does_not_grow(self):
        self.add_tasks_with_own_incident(1)
        with CaptureQueriesContext(connection) as initial:
            self.assertEqual(len(self.client.get(self.url).json()["results"]), 1)
        self.add_tasks_with_own_incident(19)
        with self.assertNumQueries(len(initial)):
            rows = self.client.get(self.url).json()["results"]
        self.assertEqual([row["report_count"] for row in rows], [1] * 20)

    def test_invalid_pages(self):
        self.make_task()
        for page in ("0", "-1", "abc", "2"):
            with self.subTest(page=page):
                response = self.client.get(self.url, {"page": page})
                self.assertEqual(response.status_code, 404)
                self.assertEqual(set(response.json()), {"detail"})

    def test_unsupported_methods(self):
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            with self.subTest(method=method):
                self.assertEqual(self.client.generic(method, self.url).status_code, 405)


class TaskFixtures:
    def setUp(self):
        super().setUp()
        self.department = Department.objects.create(name="Roads")
        self.other = Department.objects.create(name="Lighting")
        self.officer = User.objects.create_user(
            "roads@example.com", "Officer", department=self.department,
            role=User.Role.DEPARTMENT_OFFICER,
        )
        self.second = User.objects.create_user(
            "lighting@example.com", "Second officer", department=self.other,
            role=User.Role.DEPARTMENT_OFFICER,
        )
        self.citizen = User.objects.create_user("private@example.com", "Private citizen")
        self.incident = Incident.objects.create(
            category=Category.objects.create(name="Road damage", description="Faults"),
            latitude="33.6139", longitude="72.967",
        )
        self.task = DepartmentalTask.objects.create(incident=self.incident, department=self.department)
        self.report = self.make_report()
        self.url = reverse("task-detail", args=[self.task.pk])
        self.login_as(self.officer)

    def make_report(self):
        return Report.objects.create(
            citizen=self.citizen, incident=self.incident, description="Road needs repair",
            latitude=self.incident.latitude, longitude=self.incident.longitude,
            status=Report.Status.LINKED_TO_INCIDENT,
        )

    def login_as(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")

    def snapshot(self):
        return [list(model.objects.order_by("pk").values()) for model in (
            DepartmentalTask, Incident, Report, StatusHistory,
        )]


class TaskApiTestCase(TaskFixtures, APITestCase):
    def set_status(self, status, incident_status=Incident.Status.IN_PROGRESS):
        self.task.status = status
        self.task.save()
        self.incident.status = incident_status
        self.incident.save()

    def post(self, action, data=None):
        url = reverse("task-" + action, args=[self.task.pk])
        return self.client.post(url, data, format="json")

    def successful_action(self, action, expected, data=None):
        response = self.post(action, data)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.json()["status"], expected)
        self.assertEqual(response.json(), self.client.get(self.url).json())
        self.assertEqual(Report.objects.get().status, Report.Status.LINKED_TO_INCIDENT)
        return response.json()

    def assert_invalid_text(self, action, field, maximum):
        before = self.snapshot()
        for value in (None, True, [], {}, "x" * (maximum + 1)):
            with self.subTest(field=field, value_type=type(value)):
                response = self.post(action, {field: value})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(set(response.json()), {field})
                self.assertEqual(self.snapshot(), before)

    def assert_disallowed(self, action, allowed, data=None):
        for status in DepartmentalTask.Status.values:
            if status in allowed:
                continue
            with self.subTest(action=action, status=status):
                self.set_status(status)
                before = self.snapshot()
                response = self.post(action, data)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(set(response.json()), {"detail"})
                self.assertEqual(before, self.snapshot())


class TaskDetailTests(TaskApiTestCase):
    def test_exact_detail_and_read_only_get(self):
        before = self.snapshot()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(parse_datetime(data.pop("created_at")), self.task.created_at)
        self.assertEqual(parse_datetime(data["reports"][0].pop("submitted_at")), self.report.submitted_at)
        self.assertEqual(data, {
            "id": self.task.pk, "department": self.department.name, "status": self.task.status,
            "category": self.incident.category.name, "latitude": 33.6139, "longitude": 72.967,
            "field_staff_name": None, "work_note": None,
            "incident": {"id": self.incident.pk, "status": self.incident.status},
            "reports": [{"reference_number": self.report.reference_number,
                         "description": self.report.description}],
            "other_departments": [], "history": [],
        })
        self.assertEqual(self.snapshot(), before)

    def test_reports_departments_history_privacy_and_same_time_order(self):
        second = self.make_report()
        other = DepartmentalTask.objects.create(incident=self.incident, department=self.other)
        record_status_change(self.incident, self.citizen, None, self.report.status, report=self.report)
        first = record_status_change(self.incident, self.citizen, None, self.incident.status)
        record_status_change(self.incident, self.officer, None, self.task.status, task=self.task)
        record_status_change(self.incident, self.second, None, other.status, task=other)
        StatusHistory.objects.update(changed_at=first.changed_at)
        response = self.client.get(self.url)
        self.assertNotContains(response, self.citizen.email)
        self.assertNotContains(response, self.citizen.name)
        data = response.json()
        self.assertCountEqual([r["reference_number"] for r in data["reports"]],
                              [self.report.reference_number, second.reference_number])
        self.assertEqual(data["other_departments"], [{"department": self.other.name, "status": other.status}])
        self.assertEqual([(h["entity"], h["department"]) for h in data["history"]], [
            ("Incident", None), ("Task", self.department.name), ("Task", self.other.name),
        ])
        for entry in data["history"]:
            self.assertEqual(set(entry), {
                "entity", "department", "from_status", "to_status", "note", "changed_at",
            })
            self.assertIsNone(entry["from_status"])
            self.assertIsNone(entry["note"])

    def test_query_count_does_not_grow(self):
        with CaptureQueriesContext(connection) as initial:
            self.assertEqual(self.client.get(self.url).status_code, 200)
        for i in range(4):
            self.make_report()
            task = DepartmentalTask.objects.create(
                incident=self.incident, department=Department.objects.create(name=f"Area {i}"),
            )
            record_status_change(self.incident, self.officer, None, task.status, task=task)
        with self.assertNumQueries(len(initial)):
            self.assertEqual(self.client.get(self.url).status_code, 200)


class TaskAccessTests(TaskApiTestCase):
    def endpoints(self, task_id):
        return [
            ("GET", reverse("task-detail", args=[task_id])),
            ("POST", reverse("task-accept", args=[task_id])),
            ("POST", reverse("task-start", args=[task_id])),
            ("POST", reverse("task-resolve", args=[task_id])),
        ]

    def assert_access(self, expected, task_id=None):
        before = self.snapshot()
        for method, url in self.endpoints(task_id or self.task.pk):
            with self.subTest(method=method, url=url, expected=expected):
                response = self.client.generic(method, url + "?department_id=" + str(self.department.pk))
                self.assertEqual(response.status_code, expected)
                self.assertIn("detail", response.json())
                self.assertNotIn("reports", response.json())
        self.assertEqual(before, self.snapshot())

    def test_missing_invalid_expired_and_disabled(self):
        self.client.credentials()
        self.assert_access(401)
        token = AccessToken.for_user(self.officer)
        token.set_exp(lifetime=timedelta(minutes=-5))
        for value in ("invalid", token):
            self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {value}")
            self.assert_access(401)
        self.login_as(self.officer)
        self.officer.is_active = False
        self.officer.save()
        self.assert_access(401)

    def test_wrong_roles_foreign_department_and_no_department(self):
        admin = User.objects.create_user("admin@example.com", "Admin", role=User.Role.SYSTEM_ADMINISTRATOR)
        for user in (admin, self.citizen, self.second):
            self.login_as(user)
            self.assert_access(403)
        self.officer.department = None
        self.officer.save()
        self.login_as(self.officer)
        self.assert_access(403)

    def test_unknown_task(self):
        self.assert_access(404, self.task.pk + 1)

    def test_unsupported_methods(self):
        for supported, url in self.endpoints(self.task.pk):
            for method in ("GET", "POST", "PUT", "PATCH", "DELETE"):
                if method != supported:
                    self.assertEqual(self.client.generic(method, url).status_code, 405)

    def test_malformed_json_and_wrong_body_shape(self):
        before = self.snapshot()
        for method, url in self.endpoints(self.task.pk):
            if method == "POST":
                for body in ("{", "[]", "null", "42"):
                    response = self.client.post(url, body, content_type="application/json")
                    self.assertEqual(response.status_code, 400)
        self.assertEqual(self.snapshot(), before)


class AcceptTaskTests(TaskApiTestCase):
    def test_accept_ignores_overrides_and_records_task_first(self):
        data = self.successful_action("accept", DepartmentalTask.Status.ACCEPTED, {
            "id": self.task.pk + 1, "department_id": self.other.pk, "status": "resolved",
            "incident": None, "work_note": "ignored", "field_staff_name": "ignored",
        })
        self.assertEqual(data["department"], self.department.name)
        self.assertIsNone(data["work_note"])
        self.assertIsNone(data["field_staff_name"])
        self.assertEqual(data["incident"]["status"], Incident.Status.IN_PROGRESS)
        self.assertEqual([(h["entity"], h["from_status"], h["to_status"]) for h in data["history"]], [
            ("Task", DepartmentalTask.Status.ASSIGNED, DepartmentalTask.Status.ACCEPTED),
            ("Incident", Incident.Status.OPEN, Incident.Status.IN_PROGRESS),
        ])
        self.assertEqual(StatusHistory.objects.filter(changed_by=self.officer).count(), 2)
        self.assertEqual(DepartmentalTask.objects.count(), 1)
        self.assertEqual(self.post("accept").status_code, 400)
        self.assertEqual(StatusHistory.objects.count(), 2)

    def test_empty_body_no_duplicate_incident_history(self):
        self.set_status(DepartmentalTask.Status.ASSIGNED)
        data = self.successful_action("accept", DepartmentalTask.Status.ACCEPTED)
        self.assertEqual(len(data["history"]), 1)
        self.assertEqual(data["incident"]["status"], Incident.Status.IN_PROGRESS)

    def test_disallowed(self):
        self.assert_disallowed("accept", [DepartmentalTask.Status.ASSIGNED])


class TaskTransactionTests(TaskApiTestCase):
    def assert_rollback(self, action, data=None):
        before = self.snapshot()

        def fail_on_incident(*args, **kwargs):
            if "task" not in kwargs:
                raise RuntimeError("forced history failure")
            return record_status_change(*args, **kwargs)

        with patch("tasks.services.record_status_change", side_effect=fail_on_incident):
            with self.assertRaisesMessage(RuntimeError, "forced history failure"):
                self.post(action, data)
        self.assertEqual(self.snapshot(), before)

    def test_stale_task_ownership_rechecked_under_lock(self):
        DepartmentalTask.objects.filter(pk=self.task.pk).update(department=self.other)
        before = self.snapshot()
        with self.assertRaises(PermissionDenied):
            services.accept_task(self.officer, self.task)
        self.assertEqual(before, self.snapshot())

    def test_incident_save_failure_rolls_back_task_and_history(self):
        before = self.snapshot()
        with patch.object(Incident, "save", side_effect=RuntimeError("failed save")):
            with self.assertRaisesMessage(RuntimeError, "failed save"):
                services.accept_task(self.officer, self.task)
        self.assertEqual(before, self.snapshot())

    def test_resolve_rollback(self):
        self.set_status(DepartmentalTask.Status.IN_PROGRESS)
        self.assert_rollback("resolve", {"work_note": "Fixed"})

    def test_accept_rollback(self):
        self.assert_rollback("accept")

    def test_resume_rollback(self):
        self.set_status(DepartmentalTask.Status.REOPENED, Incident.Status.REOPENED)
        self.assert_rollback("start", {"field_staff_name": "New staff", "note": "On site"})


class StartTaskTests(TaskApiTestCase):
    def setUp(self):
        super().setUp()
        self.set_status(DepartmentalTask.Status.ACCEPTED)

    def test_start_trims_and_preserves_case(self):
        data = self.successful_action("start", DepartmentalTask.Status.IN_PROGRESS, {
            "field_staff_name": "  Crew A  ", "note": "  Arrived On Site  ",
            "work_note": "ignored", "department": self.other.pk, "status": "assigned",
        })
        self.assertEqual(data["field_staff_name"], "Crew A")
        self.assertIsNone(data["work_note"])
        self.assertEqual([h["note"] for h in data["history"]], ["Arrived On Site"])
        self.assertEqual(self.post("start").status_code, 400)
        self.assertEqual(StatusHistory.objects.count(), 1)

    def test_progress_visible_to_citizen_without_staff_name(self):
        self.successful_action("start", DepartmentalTask.Status.IN_PROGRESS,
                               {"field_staff_name": "Private crew", "note": "On site"})
        self.login_as(self.citizen)
        response = self.client.get(reverse("report-detail", args=[self.report.pk]))
        self.assertNotContains(response, "Private crew")
        self.assertEqual(response.json()["history"][0]["note"], "On site")

    def test_resume_preserves_old_notes_and_staff(self):
        self.task.field_staff_name = "Crew A"
        self.task.work_note = "Previous repair"
        self.set_status(DepartmentalTask.Status.REOPENED, Incident.Status.REOPENED)
        data = self.successful_action("start", DepartmentalTask.Status.IN_PROGRESS)
        self.assertEqual(data["field_staff_name"], "Crew A")
        self.assertEqual(data["work_note"], "Previous repair")
        self.assertEqual(data["incident"]["status"], Incident.Status.IN_PROGRESS)
        self.assertEqual([(h["entity"], h["note"]) for h in data["history"]],
                         [("Task", None), ("Incident", None)])

    def test_blank_fields_preserve_staff_and_save_null_note(self):
        self.task.field_staff_name = "Original"
        for blank in ("", "   "):
            self.set_status(DepartmentalTask.Status.ACCEPTED)
            data = self.successful_action("start", DepartmentalTask.Status.IN_PROGRESS,
                                          {"field_staff_name": blank, "note": blank})
            self.assertEqual(data["field_staff_name"], "Original")
            self.assertIsNone(data["history"][-1]["note"])

    def test_numeric_staff_and_progress_are_saved_as_text(self):
        for number in (123, 1.25):
            with self.subTest(number=number):
                self.set_status(DepartmentalTask.Status.ACCEPTED)
                data = self.successful_action("start", DepartmentalTask.Status.IN_PROGRESS, {
                    "field_staff_name": number, "note": number,
                })
                self.task.refresh_from_db()
                self.assertEqual(self.task.field_staff_name, str(number))
                self.assertEqual(data["field_staff_name"], str(number))
                self.assertEqual(data["history"][-1]["note"], str(number))
                self.assertEqual(self.task.history.latest("id").note, str(number))

    def test_input_types_and_limits(self):
        self.assert_invalid_text("start", "field_staff_name", 100)
        self.assert_invalid_text("start", "note", 1000)
        data = self.successful_action("start", DepartmentalTask.Status.IN_PROGRESS, {
            "field_staff_name": "A" * 100, "note": "N" * 1000,
        })
        self.assertEqual(data["field_staff_name"], "A" * 100)
        self.assertEqual(data["history"][0]["note"], "N" * 1000)

    def test_disallowed(self):
        self.assert_disallowed("start", [DepartmentalTask.Status.ACCEPTED, DepartmentalTask.Status.REOPENED])


class ResolveTaskTests(TaskApiTestCase):
    def setUp(self):
        super().setUp()
        self.set_status(DepartmentalTask.Status.IN_PROGRESS)

    def test_resolve_saves_note_timestamp_and_history_once(self):
        before = timezone.now()
        data = self.successful_action("resolve", DepartmentalTask.Status.RESOLVED, {
            "work_note": "  Repair Complete  ", "status": "closed", "field_staff_name": "ignored",
        })
        self.incident.refresh_from_db()
        self.assertEqual(self.incident.status, Incident.Status.RESOLVED)
        self.assertLessEqual(before, self.incident.resolved_at)
        self.assertLessEqual(self.incident.resolved_at, timezone.now())
        self.assertEqual(data["work_note"], "Repair Complete")
        self.assertIsNone(data["field_staff_name"])
        self.assertEqual([(h["entity"], h["note"]) for h in data["history"]],
                         [("Task", "Repair Complete"), ("Incident", None)])
        saved = self.snapshot()
        self.assertEqual(self.post("resolve", {"work_note": "Again"}).status_code, 400)
        self.assertEqual(saved, self.snapshot())

    def test_numeric_work_note_is_saved_as_text(self):
        for number in (123, 1.25):
            with self.subTest(number=number):
                self.set_status(DepartmentalTask.Status.IN_PROGRESS)
                data = self.successful_action("resolve", DepartmentalTask.Status.RESOLVED, {
                    "work_note": number,
                })
                self.task.refresh_from_db()
                self.assertEqual(self.task.work_note, str(number))
                self.assertEqual(data["work_note"], str(number))
                self.assertEqual(data["history"][-2]["note"], str(number))
                self.assertEqual(self.task.history.latest("id").note, str(number))

    def test_required_work_note(self):
        self.assert_invalid_text("resolve", "work_note", 1000)
        for data in ({}, {"work_note": ""}, {"work_note": "   "}):
            response = self.post("resolve", data)
            self.assertEqual(response.status_code, 400)
            self.assertEqual(set(response.json()), {"work_note"})
        self.assertFalse(StatusHistory.objects.exists())
        data = self.successful_action("resolve", DepartmentalTask.Status.RESOLVED, {"work_note": "x" * 1000})
        self.assertEqual(data["work_note"], "x" * 1000)

    def test_remaining_active_tasks_prevent_resolution(self):
        other = DepartmentalTask.objects.create(incident=self.incident, department=self.other)
        status = DepartmentalTask.Status
        for state in (status.ASSIGNED, status.ACCEPTED, status.IN_PROGRESS, status.REOPENED):
            other.status = state
            other.save()
            self.set_status(status.IN_PROGRESS)
            data = self.successful_action("resolve", status.RESOLVED, {"work_note": "Repaired"})
            self.assertEqual(data["incident"]["status"], Incident.Status.IN_PROGRESS)
            self.assertFalse(StatusHistory.objects.filter(task=None).exists())
            self.incident.refresh_from_db()
            self.assertIsNone(self.incident.resolved_at)

    def test_cancelled_and_resolved_tasks_do_not_block_completion(self):
        status = DepartmentalTask.Status
        for state in (status.RESOLVED, status.CANCELLED):
            DepartmentalTask.objects.create(incident=self.incident, department=self.other, status=state)
        data = self.successful_action("resolve", status.RESOLVED, {"work_note": "Repaired"})
        self.assertEqual(data["incident"]["status"], Incident.Status.RESOLVED)
        self.assertEqual(StatusHistory.objects.filter(task=None).count(), 1)

    def test_preserve_unrelated_incident_state_and_timestamp(self):
        self.incident.resolved_at = timezone.now() - timedelta(days=1)
        self.set_status(DepartmentalTask.Status.IN_PROGRESS, Incident.Status.RESOLVED)
        original = self.incident.resolved_at
        self.successful_action("resolve", DepartmentalTask.Status.RESOLVED, {"work_note": "Done"})
        self.incident.refresh_from_db()
        self.assertEqual(self.incident.resolved_at, original)
        self.assertFalse(StatusHistory.objects.filter(task=None).exists())

    def test_disallowed(self):
        self.assert_disallowed("resolve", [DepartmentalTask.Status.IN_PROGRESS], {"work_note": "Done"})


class TaskConcurrencyTests(TaskFixtures, APITransactionTestCase):
    """Both requests pass their initial lookup before either takes real PostgreSQL locks."""

    def race(self, action, second_task=None):
        self.assertEqual(connection.vendor, "postgresql")
        ready = Barrier(2, timeout=10)
        lock_task = services._lock_task

        def synchronized_lock(officer, task):
            with connection.cursor() as cursor:
                cursor.execute("SET LOCAL lock_timeout = '10s'")
            ready.wait()
            return lock_task(officer, task)

        def send(user, task):
            try:
                client = APIClient()
                client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")
                url = reverse("task-" + action, args=[task.pk])
                body = {"work_note": "Done"} if action == "resolve" else {}
                return client.post(url, body, format="json").status_code
            finally:
                connections.close_all()

        with patch("tasks.services._lock_task", synchronized_lock), ThreadPoolExecutor(max_workers=2) as pool:
            one = pool.submit(send, self.officer, self.task)
            two = pool.submit(send, self.second if second_task else self.officer, second_task or self.task)
            codes = sorted([one.result(timeout=25), two.result(timeout=25)])
        self.assertEqual(codes, [200, 200] if second_task else [200, 400])
        self.task.refresh_from_db()
        self.incident.refresh_from_db()
        self.assertEqual(StatusHistory.objects.filter(task=self.task).count(), 1)
        self.assertEqual(StatusHistory.objects.filter(task=None).count(), int(action != "start"))
        self.assertEqual(DepartmentalTask.objects.count(), 2 if second_task else 1)

    def prepare_active(self, status):
        self.task.status = status
        self.task.save()
        self.incident.status = Incident.Status.IN_PROGRESS
        self.incident.save()

    def test_simultaneous_accept(self):
        self.race("accept")
        self.assertEqual(self.task.status, DepartmentalTask.Status.ACCEPTED)
        self.assertEqual(self.incident.status, Incident.Status.IN_PROGRESS)

    def test_simultaneous_start(self):
        self.prepare_active(DepartmentalTask.Status.ACCEPTED)
        self.race("start")
        self.assertEqual(self.task.status, DepartmentalTask.Status.IN_PROGRESS)
        self.assertEqual(self.incident.status, Incident.Status.IN_PROGRESS)

    def test_simultaneous_resolve(self):
        self.prepare_active(DepartmentalTask.Status.IN_PROGRESS)
        self.race("resolve")
        self.assertEqual(self.task.status, DepartmentalTask.Status.RESOLVED)
        self.assertEqual(self.incident.status, Incident.Status.RESOLVED)
        self.assertIsNotNone(self.incident.resolved_at)

    def test_two_departments_resolving_one_incident(self):
        self.prepare_active(DepartmentalTask.Status.IN_PROGRESS)
        other = DepartmentalTask.objects.create(
            incident=self.incident, department=self.other, status=DepartmentalTask.Status.IN_PROGRESS,
        )
        self.race("resolve", other)
        self.assertEqual(DepartmentalTask.objects.filter(status=DepartmentalTask.Status.RESOLVED).count(), 2)
        self.assertEqual(StatusHistory.objects.filter(task=other).count(), 1)
        self.assertEqual(self.incident.status, Incident.Status.RESOLVED)
        self.assertIsNotNone(self.incident.resolved_at)
