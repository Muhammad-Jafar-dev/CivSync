import json
import os
from datetime import datetime, timezone
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils.dateparse import parse_datetime
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from accounts.models import User
from configuration.management.commands.seed_demo import DATA_FILE
from configuration.models import Category, Department, ResponsibilityRule
from incidents.models import Incident, StatusHistory
from incidents.services import record_status_change
from tasks.models import DepartmentalTask

from .models import Photo, Report, new_reference_number
from .services import submit_report


class ReportModelTests(TestCase):
    def setUp(self):
        self.citizen = User.objects.create_user("c@example.com", "C", "Secret-pass-123")
        category = Category.objects.create(name="Garbage", description="x")
        self.incident = Incident.objects.create(category=category, latitude="33.62", longitude="72.98")

    def make_report(self):
        return Report.objects.create(
            citizen=self.citizen, incident=self.incident,
            description="Garbage not collected for a week", latitude="33.62", longitude="72.98",
        )

    def test_reference_numbers_are_unique(self):
        self.assertNotEqual(self.make_report().reference_number, self.make_report().reference_number)

    def test_supporter_count_counts_linked_reports(self):
        self.make_report()
        self.make_report()
        self.assertEqual(self.incident.supporter_count, 2)

    def test_photo_must_belong_to_a_report_or_a_task(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Photo.objects.create(file_path="reports/x.jpg")


class ReferenceNumberTests(TestCase):
    def test_date_is_the_date_in_pakistan(self):
        # 20:00 UTC on 4 January is already 01:00 on 5 January in Pakistan.
        with patch("django.utils.timezone.now", return_value=datetime(2027, 1, 4, 20, tzinfo=timezone.utc)):
            self.assertTrue(new_reference_number().startswith("CS-270105-"))


class SubmitReportTests(APITestCase):
    """T-04, UC-04: POST /api/reports/ with the team demo data."""

    @classmethod
    def setUpTestData(cls):
        with patch.dict(os.environ, {"DEMO_PASSWORD": "Made-up-pass-123"}):
            call_command("seed_demo", stdout=StringIO())
        cls.demo = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        cls.citizen = User.objects.get(email="citizen1@example.com")
        cls.streetlights = Category.objects.get(name="Streetlights")

    def setUp(self):
        self.url = reverse("report-list")
        self.log_in(self.citizen)

    def log_in(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")

    def report_data(self, **changes):
        """Demo report S13: Streetlights in Sector I-14, the responsibility of CDA."""
        data = {
            "category": self.streetlights.id,
            "description": "The streetlights on our street have been off for ten days.",
            "latitude": 33.6139,
            "longitude": 72.967,
        }
        data.update(changes)
        return data

    def submit(self, **changes):
        return self.client.post(self.url, self.report_data(**changes), format="json")

    def row_counts(self):
        """Number of incidents, reports, tasks and history entries."""
        return tuple(
            model.objects.count() for model in (Incident, Report, DepartmentalTask, StatusHistory)
        )

    def history(self):
        """Every history entry in the order of the contract."""
        rows = []
        for entry in StatusHistory.objects.order_by("changed_at", "id"):
            entity = "Report" if entry.report else "Task" if entry.task else "Incident"
            rows.append((entity, entry.from_status, entry.to_status))
            self.assertEqual(entry.changed_by, self.citizen)
            self.assertEqual(entry.incident, Incident.objects.get())
        return rows

    def assert_refused(self, field, data):
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(list(response.json()), [field])
        self.assertEqual(self.row_counts(), (0, 0, 0, 0))

    # Routing

    def test_demo_sample_reports_go_to_the_expected_department(self):
        departments = {row["code"]: row["name"] for row in self.demo["departments"]}
        categories = {row["code"]: row["name"] for row in self.demo["categories"]}
        self.assertEqual(len(self.demo["sample_reports"]), 16)
        for sample in self.demo["sample_reports"]:
            with self.subTest(sample=sample["id"]):
                self.log_in(User.objects.get(email=sample["citizen"]))
                response = self.submit(
                    category=Category.objects.get(name=categories[sample["category"]]).id,
                    description=sample["description"],
                    latitude=sample["latitude"], longitude=sample["longitude"],
                )
                self.assertEqual(response.status_code, 201)
                if sample["expected"] == "PENDING_REVIEW":
                    expected = (Report.Status.PENDING_ADMIN_REVIEW, [])
                else:
                    expected = (Report.Status.LINKED_TO_INCIDENT, [departments[sample["expected"]]])
                self.assertEqual((response.json()["status"], response.json()["departments"]), expected)

    def test_routed_report_answer_and_saved_rows(self):
        response = self.submit()
        self.assertEqual(self.url, "/api/reports/")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.row_counts(), (1, 1, 1, 4))

        report = Report.objects.get()
        incident = Incident.objects.get()
        task = DepartmentalTask.objects.get()
        body = response.json()
        submitted_at = body.pop("submitted_at")
        self.assertEqual(parse_datetime(submitted_at), report.submitted_at)
        self.assertTrue(submitted_at.endswith("+05:00"))
        self.assertEqual(body, {
            "id": report.id,
            "reference_number": report.reference_number,
            "category": "Streetlights",
            "status": "LinkedToIncident",
            "incident": {"id": incident.id, "status": "Open"},
            "departments": ["Capital Development Authority"],
        })

        self.assertEqual(report.citizen, self.citizen)
        self.assertEqual(report.incident, incident)
        self.assertEqual(report.status, Report.Status.LINKED_TO_INCIDENT)
        self.assertEqual(incident.category, self.streetlights)
        self.assertEqual(task.incident, incident)
        self.assertEqual(task.status, DepartmentalTask.Status.ASSIGNED)
        self.assertEqual(self.history(), [
            ("Report", None, "Submitted"),
            ("Incident", None, "Open"),
            ("Task", None, "Assigned"),
            ("Report", "Submitted", "LinkedToIncident"),
        ])

    def assert_admin_review(self, **changes):
        response = self.submit(**changes)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["status"], "PendingAdminReview")
        self.assertEqual(response.json()["incident"]["status"], "Open")
        self.assertEqual(response.json()["departments"], [])
        self.assertEqual(Report.objects.get().status, Report.Status.PENDING_ADMIN_REVIEW)
        self.assertEqual(self.row_counts(), (1, 1, 0, 3))
        self.assertEqual(self.history(), [
            ("Report", None, "Submitted"),
            ("Incident", None, "Open"),
            ("Report", "Submitted", "PendingAdminReview"),
        ])

    def test_category_other_goes_to_admin_review(self):
        # Even with a rule for Other, the Administrator decides (DEC-011).
        other = Category.objects.get(name="Other")
        rule = ResponsibilityRule.objects.get(category=self.streetlights, service_area__name="Sector I-14")
        ResponsibilityRule.objects.create(
            category=other, service_area=rule.service_area, department=rule.department,
        )
        self.assert_admin_review(category=other.id)

    def test_pin_outside_every_area_goes_to_admin_review(self):
        self.assert_admin_review(latitude=33.6248, longitude=72.9714)

    def test_missing_rule_goes_to_admin_review(self):
        ResponsibilityRule.objects.filter(category=self.streetlights).delete()
        self.assert_admin_review()

    def test_inactive_department_goes_to_admin_review(self):
        Department.objects.filter(name="Capital Development Authority").update(is_active=False)
        self.assert_admin_review()

    # Input

    def test_pin_is_rounded_to_6_decimals_before_routing_and_saving(self):
        # The exact pin is just outside Chishtiabad. The rounded pin is on its border.
        garbage = Category.objects.get(name="Garbage")
        response = self.submit(category=garbage.id, latitude=33.62050000049, longitude=72.97269999951)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["departments"], ["RCB Sanitation"])
        for record in (Report.objects.get(), Incident.objects.get()):
            self.assertEqual(record.latitude, Decimal("33.620500"))
            self.assertEqual(record.longitude, Decimal("72.972700"))

    def test_wrong_descriptions_are_refused(self):
        for description in ("a" * 9, "a" * 1001, " " * 20, "  " + "a" * 9 + "  "):
            with self.subTest(length=len(description)):
                self.assert_refused("description", self.report_data(description=description))

    def test_description_limits_are_accepted_and_outer_spaces_removed(self):
        for length in (10, 1000):
            with self.subTest(length=length):
                response = self.submit(description="  " + "a" * length + "  ")
                self.assertEqual(response.status_code, 201)
                report = Report.objects.get(id=response.json()["id"])
                self.assertEqual(report.description, "a" * length)

    def test_missing_fields_are_refused(self):
        for field in ("category", "description", "latitude", "longitude"):
            with self.subTest(field=field):
                data = self.report_data()
                del data[field]
                self.assert_refused(field, data)

    def test_unknown_or_inactive_category_is_refused(self):
        inactive = Category.objects.create(name="Old category", description="x", is_active=False)
        for category in (999999, inactive.id):
            with self.subTest(category=category):
                self.assert_refused("category", self.report_data(category=category))

    def test_category_switched_off_later_is_refused(self):
        self.assertEqual(self.submit().status_code, 201)
        Category.objects.filter(id=self.streetlights.id).update(is_active=False)
        self.assertEqual(self.submit().status_code, 400)
        self.assertEqual(Report.objects.count(), 1)

    def test_wrong_coordinates_are_refused(self):
        wrong_values = {
            "latitude": ("north", "NaN", 90.1, -90.1),
            "longitude": ("east", "NaN", 180.1, -180.1),
        }
        for field, values in wrong_values.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    self.assert_refused(field, self.report_data(**{field: value}))

    def test_extra_fields_cannot_change_the_report(self):
        other_citizen = User.objects.get(email="citizen2@example.com")
        response = self.submit(
            status=Report.Status.CLOSED, citizen=other_citizen.id, reference_number="CS-000000-FAKE00",
        )
        self.assertEqual(response.status_code, 201)
        report = Report.objects.get()
        self.assertEqual(report.status, Report.Status.LINKED_TO_INCIDENT)
        self.assertEqual(report.citizen, self.citizen)
        self.assertNotEqual(report.reference_number, "CS-000000-FAKE00")

    # Access

    def test_no_token_is_refused(self):
        self.client.credentials()
        self.assertEqual(self.submit().status_code, 401)
        self.assertEqual(self.row_counts(), (0, 0, 0, 0))

    def test_officer_and_administrator_are_refused(self):
        for email in ("officer.cda@example.com", "admin@example.com"):
            with self.subTest(email=email):
                self.log_in(User.objects.get(email=email))
                self.assertEqual(self.submit().status_code, 403)
                self.assertEqual(self.row_counts(), (0, 0, 0, 0))

    # One transaction (NFR-03)

    def test_error_at_the_last_step_leaves_nothing(self):
        counts_before_error = []

        def fail_on_last_entry(incident, changed_by, from_status, to_status, **links):
            if to_status == Report.Status.LINKED_TO_INCIDENT:
                counts_before_error.append(self.row_counts())
                raise RuntimeError("forced error")
            return record_status_change(incident, changed_by, from_status, to_status, **links)

        with patch("reports.services.record_status_change", side_effect=fail_on_last_entry):
            with self.assertRaisesMessage(RuntimeError, "forced error"):
                submit_report(self.citizen, self.streetlights, "Streetlights are off", 33.6139, 72.967)

        self.assertEqual(counts_before_error, [(1, 1, 1, 3)])
        self.assertEqual(self.row_counts(), (0, 0, 0, 0))
