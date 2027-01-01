import json
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.db import IntegrityError, connection, transaction
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils.dateparse import parse_datetime
from django.utils.timezone import localtime
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from accounts.models import User
from configuration.management.commands.seed_demo import DATA_FILE
from configuration.models import Category, Department, ResponsibilityRule
from incidents.models import Incident, StatusHistory
from incidents.services import record_status_change
from tasks.models import DepartmentalTask
from tasks.services import create_task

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


class ReportApiTestCase(APITestCase):
    """Shared setup of the report API tests: the team demo data and a logged-in citizen."""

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


class SubmitReportTests(ReportApiTestCase):
    """T-04, UC-04: POST /api/reports/ with the team demo data."""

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


class TrackReportTestCase(ReportApiTestCase):
    """Shared helpers of the T-05 tests. Officer actions (T-06) are not built, so statuses are set directly."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.other_citizen = User.objects.get(email="citizen2@example.com")
        cls.officer = User.objects.get(email="officer.cda@example.com")

    def make_report(self, citizen=None, **changes):
        """A report saved by the T-04 service: demo report S13, routed to CDA."""
        data = self.report_data(**changes)
        data["category"] = Category.objects.get(id=data["category"])
        return submit_report(citizen or self.citizen, **data)

    def join(self, citizen, incident):
        """A second report on the same incident. Joining (UC-05) is not built."""
        report = Report.objects.create(
            citizen=citizen, incident=incident, latitude="33.6139", longitude="72.967",
            description="Our whole lane is dark at night.", status=Report.Status.LINKED_TO_INCIDENT,
        )
        record_status_change(incident, citizen, None, Report.Status.SUBMITTED, report=report)
        record_status_change(
            incident, citizen, Report.Status.SUBMITTED, Report.Status.LINKED_TO_INCIDENT, report=report,
        )
        return report

    def change_status(self, record, new_status, note=None):
        """Change a task or an incident as an officer, with its history entry."""
        is_task = isinstance(record, DepartmentalTask)
        old_status = record.status
        record.status = new_status
        record.save()
        record_status_change(
            record.incident if is_task else record, self.officer, old_status, new_status,
            task=record if is_task else None, note=note,
        )

    def detail_url(self, report_id):
        return reverse("report-detail", args=[report_id])

    def get_detail(self, report):
        response = self.client.get(self.detail_url(report.id))
        self.assertEqual(response.status_code, 200)
        return response.json()

    def moves(self, body):
        """The history of an answer without times and notes."""
        return [(e["entity"], e["department"], e["from_status"], e["to_status"]) for e in body["history"]]

    def count_queries(self, url):
        with CaptureQueriesContext(connection) as queries:
            self.assertEqual(self.client.get(url).status_code, 200)
        return len(queries)


class MyReportsTests(TrackReportTestCase):
    """T-05, UC-06: GET /api/reports/."""

    def get_page(self, page=1):
        response = self.client.get(self.url, {"page": page})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_item_has_the_agreed_fields_and_values(self):
        report = self.make_report()
        Incident.objects.update(status=Incident.Status.IN_PROGRESS)
        body = self.client.get(self.url).json()
        submitted_at = body["results"][0].pop("submitted_at")
        self.assertEqual(parse_datetime(submitted_at), report.submitted_at)
        self.assertTrue(submitted_at.endswith("+05:00"))
        self.assertEqual(body, {"count": 1, "next": None, "previous": None, "results": [{
            "id": report.id,
            "reference_number": report.reference_number,
            "category": "Streetlights",
            "status": "LinkedToIncident",
            "incident_status": "InProgress",
        }]})

    def test_no_reports_gives_an_empty_list(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"count": 0, "next": None, "previous": None, "results": []})

    def test_only_own_reports_are_listed(self):
        own = self.make_report()
        self.make_report(self.other_citizen)
        self.join(self.other_citizen, own.incident)
        body = self.get_page()
        self.assertEqual(body["count"], 1)
        self.assertEqual([item["id"] for item in body["results"]], [own.id])

    def test_21_reports_fill_two_pages_newest_first(self):
        reports = [self.make_report() for _ in range(21)]
        newest = reports[0].submitted_at
        for number, report in enumerate(reports):
            # The first saved report gets the newest time, so time and id give opposite orders.
            Report.objects.filter(id=report.id).update(submitted_at=newest - timedelta(hours=number))

        first, second = self.get_page(1), self.get_page(2)
        self.assertEqual((first["count"], second["count"]), (21, 21))
        self.assertEqual((len(first["results"]), len(second["results"])), (20, 1))
        ids = [item["id"] for item in first["results"] + second["results"]]
        self.assertEqual(ids, [report.id for report in reports])
        self.assertEqual((first["next"], first["previous"]), ("http://testserver/api/reports/?page=2", None))
        self.assertEqual((second["next"], second["previous"]), (None, "http://testserver/api/reports/"))

    def test_reports_with_the_same_time_are_ordered_by_id(self):
        reports = [self.make_report() for _ in range(3)]
        for report in (reports[1], reports[2], reports[0]):
            Report.objects.filter(id=report.id).update(submitted_at=reports[0].submitted_at)
        self.assertEqual(
            [item["id"] for item in self.get_page()["results"]],
            [reports[2].id, reports[1].id, reports[0].id],
        )

    def test_page_that_does_not_exist_gives_404(self):
        self.make_report()
        for page in ("99", "x"):
            with self.subTest(page=page):
                response = self.client.get(self.url, {"page": page})
                self.assertEqual(response.status_code, 404)
                self.assertEqual(list(response.json()), ["detail"])

    def test_queries_do_not_grow_with_more_reports(self):
        self.make_report()
        queries_for_one = self.count_queries(self.url)
        for _ in range(19):
            self.make_report()
        self.assertEqual(len(self.get_page()["results"]), 20)
        self.assertEqual(self.count_queries(self.url), queries_for_one)


class ReportDetailTests(TrackReportTestCase):
    """T-05, UC-06: GET /api/reports/{id}/."""

    CDA = "Capital Development Authority"

    def test_new_routed_report_matches_the_contract(self):
        report = self.make_report()
        times = [
            localtime(entry.changed_at).isoformat() for entry in StatusHistory.objects.order_by("id")
        ]
        self.assertEqual(self.detail_url(report.id), f"/api/reports/{report.id}/")
        body = self.get_detail(report)
        self.assertTrue(body["submitted_at"].endswith("+05:00"))
        self.assertEqual(body, {
            "id": report.id,
            "reference_number": report.reference_number,
            "category": "Streetlights",
            "description": "The streetlights on our street have been off for ten days.",
            "latitude": 33.6139,
            "longitude": 72.967,
            "status": "LinkedToIncident",
            "submitted_at": localtime(report.submitted_at).isoformat(),
            "incident": {"id": report.incident_id, "status": "Open"},
            "tasks": [{"department": self.CDA, "status": "Assigned", "work_note": None}],
            "is_confirmed": False,
            "can_respond": False,
            "history": [
                {"entity": "Report", "department": None, "from_status": None,
                 "to_status": "Submitted", "note": None, "changed_at": times[0]},
                {"entity": "Incident", "department": None, "from_status": None,
                 "to_status": "Open", "note": None, "changed_at": times[1]},
                {"entity": "Task", "department": self.CDA, "from_status": None,
                 "to_status": "Assigned", "note": None, "changed_at": times[2]},
                {"entity": "Report", "department": None, "from_status": "Submitted",
                 "to_status": "LinkedToIncident", "note": None, "changed_at": times[3]},
            ],
        })

    def test_report_in_admin_review(self):
        body = self.get_detail(self.make_report(category=Category.objects.get(name="Other").id))
        self.assertEqual(body["status"], "PendingAdminReview")
        self.assertEqual(body["incident"]["status"], "Open")
        self.assertEqual(body["tasks"], [])
        self.assertIs(body["can_respond"], False)
        self.assertEqual(self.moves(body), [
            ("Report", None, None, "Submitted"),
            ("Incident", None, None, "Open"),
            ("Report", None, "Submitted", "PendingAdminReview"),
        ])

    def test_location_is_a_number_in_the_json(self):
        response = self.client.get(self.detail_url(self.make_report().id))
        self.assertIn('"latitude":33.6139,"longitude":72.967,', response.content.decode())

    def test_resolved_report_shows_the_notes_and_can_be_answered(self):
        report = self.make_report()
        incident, task = report.incident, DepartmentalTask.objects.get()
        self.change_status(task, DepartmentalTask.Status.ACCEPTED)
        self.change_status(incident, Incident.Status.IN_PROGRESS)
        self.change_status(task, DepartmentalTask.Status.IN_PROGRESS, note="Team sent to check the lamps")
        task.work_note = "Lamp replaced"
        self.change_status(task, DepartmentalTask.Status.RESOLVED, note="Lamp replaced")
        self.change_status(incident, Incident.Status.RESOLVED)

        body = self.get_detail(report)
        self.assertEqual(body["status"], "LinkedToIncident")
        self.assertEqual(body["incident"], {"id": incident.id, "status": "Resolved"})
        self.assertEqual(body["tasks"], [
            {"department": self.CDA, "status": "Resolved", "work_note": "Lamp replaced"},
        ])
        self.assertIs(body["is_confirmed"], False)
        self.assertIs(body["can_respond"], True)
        self.assertEqual(self.moves(body)[4:], [
            ("Task", self.CDA, "Assigned", "Accepted"),
            ("Incident", None, "Open", "InProgress"),
            ("Task", self.CDA, "Accepted", "InProgress"),
            ("Task", self.CDA, "InProgress", "Resolved"),
            ("Incident", None, "InProgress", "Resolved"),
        ])
        self.assertEqual(
            [entry["note"] for entry in body["history"]][4:],
            [None, None, "Team sent to check the lamps", "Lamp replaced", None],
        )

    def test_can_respond_only_when_resolved_and_not_confirmed(self):
        report = self.make_report()
        self.assertEqual(len(Incident.Status.values), 6)
        for status in Incident.Status.values:
            with self.subTest(status=status):
                Incident.objects.filter(id=report.incident_id).update(status=status)
                self.assertIs(self.get_detail(report)["can_respond"], status == "Resolved")

        Incident.objects.filter(id=report.incident_id).update(status=Incident.Status.RESOLVED)
        Report.objects.filter(id=report.id).update(is_confirmed=True)
        body = self.get_detail(report)
        self.assertIs(body["is_confirmed"], True)
        self.assertIs(body["can_respond"], False)

    def test_history_is_ordered_by_time_then_id(self):
        report = self.make_report()
        entries = list(StatusHistory.objects.order_by("id"))
        same_time = entries[0].changed_at
        for entry in (entries[2], entries[3], entries[1], entries[0]):
            StatusHistory.objects.filter(id=entry.id).update(changed_at=same_time)
        in_saved_order = ["Submitted", "Open", "Assigned", "LinkedToIncident"]
        self.assertEqual([e["to_status"] for e in self.get_detail(report)["history"]], in_saved_order)

        # An earlier time comes first, even with the highest id.
        StatusHistory.objects.filter(id=entries[3].id).update(changed_at=same_time - timedelta(hours=1))
        self.assertEqual(
            [e["to_status"] for e in self.get_detail(report)["history"]],
            ["LinkedToIncident", "Submitted", "Open", "Assigned"],
        )

    def test_two_citizens_on_one_incident_see_only_their_own_report_entries(self):
        first = self.make_report()
        second = self.join(self.other_citizen, first.incident)
        for report in (first, second):
            # The note shows which report an entry belongs to.
            StatusHistory.objects.filter(report=report).update(note=f"Entry of report {report.id}")

        shared = [("Incident", None, None, "Open"), ("Task", self.CDA, None, "Assigned")]
        submitted = ("Report", None, None, "Submitted")
        linked = ("Report", None, "Submitted", "LinkedToIncident")
        cases = (
            (self.citizen, first, [submitted, *shared, linked]),
            (self.other_citizen, second, [*shared, submitted, linked]),
        )
        for citizen, report, expected in cases:
            with self.subTest(citizen=citizen.email):
                self.log_in(citizen)
                body = self.get_detail(report)
                self.assertEqual(self.moves(body), expected)
                notes = [e["note"] for e in body["history"] if e["entity"] == "Report"]
                self.assertEqual(notes, [f"Entry of report {report.id}"] * 2)

    def test_own_entries_on_an_older_incident_are_still_shown(self):
        report = self.make_report()
        new_incident = Incident.objects.create(
            category=self.streetlights, latitude="33.6139", longitude="72.967",
        )
        record_status_change(new_incident, self.officer, None, new_incident.status)
        Report.objects.filter(id=report.id).update(incident=new_incident)

        body = self.get_detail(report)
        self.assertEqual(body["incident"]["id"], new_incident.id)
        self.assertEqual(self.moves(body), [
            ("Report", None, None, "Submitted"),
            ("Report", None, "Submitted", "LinkedToIncident"),
            ("Incident", None, None, "Open"),
        ])

    def test_two_tasks_show_their_own_departments(self):
        report = self.make_report()
        fgeha = Department.objects.get(name="Federal Government Employees Housing Authority")
        second_task = create_task(report.incident, fgeha, self.officer)
        self.change_status(second_task, DepartmentalTask.Status.ACCEPTED)

        body = self.get_detail(report)
        self.assertEqual(body["tasks"], [
            {"department": self.CDA, "status": "Assigned", "work_note": None},
            {"department": fgeha.name, "status": "Accepted", "work_note": None},
        ])
        self.assertEqual([move for move in self.moves(body) if move[0] == "Task"], [
            ("Task", self.CDA, None, "Assigned"),
            ("Task", fgeha.name, None, "Assigned"),
            ("Task", fgeha.name, "Assigned", "Accepted"),
        ])

    def test_private_data_is_never_returned(self):
        report = self.make_report()
        other = self.join(self.other_citizen, report.incident)
        task = DepartmentalTask.objects.get()
        task.field_staff_name = "Field Worker Bashir"
        self.change_status(task, DepartmentalTask.Status.ACCEPTED)

        response = self.client.get(self.detail_url(report.id))
        self.assertEqual(response.status_code, 200)
        text = response.content.decode()
        self.assertIn('"to_status":"Accepted"', text)
        private_values = (
            self.officer.name, self.officer.email, task.field_staff_name, self.other_citizen.name,
            self.other_citizen.email, other.description, other.reference_number,
        )
        for value in private_values:
            with self.subTest(value=value):
                self.assertNotIn(value, text)

    def test_queries_do_not_grow_with_more_tasks_and_history(self):
        report = self.make_report()
        url = self.detail_url(report.id)
        queries_before = self.count_queries(url)
        for department in Department.objects.exclude(name=self.CDA):
            task = create_task(report.incident, department, self.officer)
            self.change_status(task, DepartmentalTask.Status.ACCEPTED)
        body = self.get_detail(report)
        self.assertEqual((len(body["tasks"]), len(body["history"])), (6, 14))
        self.assertEqual(self.count_queries(url), queries_before)


class TrackReportAccessTests(TrackReportTestCase):
    """T-05, NFR-02: who may read the list and the detail."""

    def setUp(self):
        super().setUp()
        self.report = self.make_report()
        self.addresses = (self.url, self.detail_url(self.report.id))

    def assert_only_detail(self, response, status_code):
        self.assertEqual(response.status_code, status_code)
        self.assertEqual(list(response.json()), ["detail"])

    def test_report_of_another_citizen_is_refused(self):
        self.log_in(self.other_citizen)
        self.assert_only_detail(self.client.get(self.detail_url(self.report.id)), 403)

    def test_report_that_does_not_exist_gives_404(self):
        self.assert_only_detail(self.client.get(self.detail_url(999999)), 404)

    def test_no_token_is_refused(self):
        self.client.credentials()
        for address in self.addresses:
            with self.subTest(address=address):
                self.assert_only_detail(self.client.get(address), 401)

    def test_officer_and_administrator_are_refused(self):
        for email in ("officer.cda@example.com", "admin@example.com"):
            self.log_in(User.objects.get(email=email))
            for address in self.addresses:
                with self.subTest(email=email, address=address):
                    self.assert_only_detail(self.client.get(address), 403)

    def test_report_cannot_be_changed_or_deleted(self):
        rows_before = (self.row_counts(), Report.objects.values().get())
        for method in (self.client.delete, self.client.put, self.client.patch):
            with self.subTest(method=method.__name__):
                response = method(
                    self.detail_url(self.report.id), {"description": "Changed description"}, format="json",
                )
                self.assert_only_detail(response, 405)
                self.assertEqual((self.row_counts(), Report.objects.values().get()), rows_before)
