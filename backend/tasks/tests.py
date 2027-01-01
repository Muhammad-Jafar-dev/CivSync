"""Tests: Tasks module (UC-08, UC-09, UC-12, UC-13, UC-20)."""
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from accounts.models import User
from configuration.models import Category, Department
from incidents.models import Incident
from reports.models import Report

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
