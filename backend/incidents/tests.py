"""Tests: Incidents module (UC-07, UC-10, UC-11, UC-19, UC-21)."""
import os
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
from threading import Barrier
from unittest.mock import patch

from django.core.management import call_command
from django.db import connection, connections, transaction
from django.urls import reverse
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.test import APIClient, APITestCase, APITransactionTestCase
from rest_framework_simplejwt.tokens import AccessToken

from accounts.models import User
from configuration.models import Category
from reports.models import Report
from reports.services import submit_report
from tasks.models import DepartmentalTask
from tasks.services import accept_task, create_task, resolve_task, start_task

from .models import Incident, StatusHistory
from .services import record_status_change, respond_to_resolution

CLOSED = {"incident_status": "Closed", "report_status": "Closed"}
CONFIRMED = {"incident_status": "Resolved", "report_status": "LinkedToIncident"}
REOPENED = {"incident_status": "Reopened", "report_status": "LinkedToIncident"}


class RespondFixtures:
    """Shared setup: the team demo data and one incident that CDA resolved."""

    @classmethod
    def load_demo(cls):
        with patch.dict(os.environ, {"DEMO_PASSWORD": "Made-up-pass-123"}):
            call_command("seed_demo", stdout=StringIO())
        cls.citizen = User.objects.get(email="citizen1@example.com")
        cls.other_citizen = User.objects.get(email="citizen2@example.com")
        cls.officer = User.objects.get(email="officer.cda@example.com")
        cls.other_officer = User.objects.get(email="officer.sanitation@example.com")
        cls.admin = User.objects.get(email="admin@example.com")

    def make_resolved(self):
        """Demo report S13 (Streetlights in Sector I-14), resolved by the CDA officer."""
        self.report = submit_report(
            self.citizen, Category.objects.get(name="Streetlights"),
            "The streetlights on our street have been off for ten days.", 33.6139, 72.967,
        )
        self.incident = self.report.incident
        self.task = self.incident.tasks.get()
        self.url = reverse("incident-respond", args=[self.incident.id])
        accept_task(self.officer, self.task)
        self.finish(self.officer, self.task)
        self.reload()

    def finish(self, officer, task, note="Lamp replaced"):
        """Start or resume the task, then resolve it."""
        start_task(officer, task, "Team A")
        resolve_task(officer, task, note)

    def add_report(self, citizen):
        """A second report on the same incident. Joining (UC-05) is not built."""
        return Report.objects.create(
            citizen=citizen, incident=self.incident, latitude="33.6139", longitude="72.967",
            description="Our whole lane is dark at night.", status=Report.Status.LINKED_TO_INCIDENT,
        )

    def reload(self):
        for record in (self.incident, self.report, self.task):
            record.refresh_from_db()

    def client_for(self, user):
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")
        return client

    def answer(self, resolved, citizen=None):
        return self.client_for(citizen or self.citizen).post(self.url, {"resolved": resolved}, format="json")

    def assert_answer(self, response, expected):
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json(), expected)
        self.reload()

    def snapshot(self):
        return [list(model.objects.order_by("pk").values()) for model in (
            Incident, Report, DepartmentalTask, StatusHistory,
        )]

    def last_entry_id(self):
        return StatusHistory.objects.latest("id").id

    def new_entries(self, last_id):
        """The entries saved after last_id, in the order of the contract: (record, from, to, changed by, note)."""
        entries = StatusHistory.objects.filter(id__gt=last_id).order_by("changed_at", "id")
        return [
            (entry.report or entry.task or entry.incident, entry.from_status, entry.to_status,
             entry.changed_by, entry.note)
            for entry in entries
        ]


class RespondTestCase(RespondFixtures, APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.load_demo()

    def setUp(self):
        self.make_resolved()


class SolvedTests(RespondTestCase):
    """T-07, UC-07: the citizen answers Solved."""

    def test_one_citizen_closes_the_incident_and_the_report(self):
        resolved_at, last_id = self.incident.resolved_at, self.last_entry_id()
        self.assertEqual(self.url, f"/api/incidents/{self.incident.id}/respond/")
        self.assert_answer(self.answer(True), CLOSED)
        self.assertEqual(self.incident.status, Incident.Status.CLOSED)
        self.assertEqual(self.report.status, Report.Status.CLOSED)
        self.assertIs(self.report.is_confirmed, True)
        self.assertIsNotNone(resolved_at)
        self.assertEqual(self.incident.resolved_at, resolved_at)
        self.assertEqual(self.task.status, DepartmentalTask.Status.RESOLVED)
        self.assertEqual(self.new_entries(last_id), [
            (self.incident, "Resolved", "Closed", self.citizen, None),
            (self.report, "LinkedToIncident", "Closed", self.citizen, None),
        ])

    def test_two_citizens_close_it_together(self):
        second = self.add_report(self.other_citizen)
        last_id = self.last_entry_id()

        self.assert_answer(self.answer(True), CONFIRMED)
        second.refresh_from_db()
        self.assertEqual((self.report.is_confirmed, second.is_confirmed), (True, False))
        self.assertEqual(self.incident.status, Incident.Status.RESOLVED)
        self.assertEqual({self.report.status, second.status}, {Report.Status.LINKED_TO_INCIDENT})
        self.assertEqual(self.new_entries(last_id), [])

        self.assert_answer(self.answer(True, self.other_citizen), CLOSED)
        second.refresh_from_db()
        self.assertEqual((self.report.is_confirmed, second.is_confirmed), (True, True))
        self.assertEqual(self.new_entries(last_id), [
            (self.incident, "Resolved", "Closed", self.other_citizen, None),
            (self.report, "LinkedToIncident", "Closed", self.other_citizen, None),
            (second, "LinkedToIncident", "Closed", self.other_citizen, None),
        ])


class StillUnresolvedTests(RespondTestCase):
    """T-07, UC-07: the citizen answers Still unresolved (DEC-029)."""

    def add_task(self, status=None):
        """A task of a second department, with the given status set directly."""
        task = create_task(self.incident, self.other_officer.department, self.officer)
        if status:
            task.status = status
            task.save()
        return task

    def test_incident_and_task_are_reopened(self):
        last_id, task_id = self.last_entry_id(), self.task.id
        self.assert_answer(self.answer(False), REOPENED)
        self.assertEqual(self.incident.status, Incident.Status.REOPENED)
        self.assertIsNone(self.incident.resolved_at)
        self.assertEqual(self.report.status, Report.Status.LINKED_TO_INCIDENT)
        self.assertEqual(self.incident.tasks.get().id, task_id)
        self.assertEqual(self.task.status, DepartmentalTask.Status.REOPENED)
        self.assertEqual((self.task.work_note, self.task.field_staff_name), ("Lamp replaced", "Team A"))
        self.assertEqual(self.new_entries(last_id), [
            (self.incident, "Resolved", "Reopened", self.citizen, None),
            (self.task, "Resolved", "Reopened", self.citizen, None),
        ])

    def test_cancelled_task_does_not_change(self):
        cancelled = self.add_task(DepartmentalTask.Status.CANCELLED)
        last_id = self.last_entry_id()
        self.assert_answer(self.answer(False), REOPENED)
        cancelled.refresh_from_db()
        self.assertEqual(cancelled.status, DepartmentalTask.Status.CANCELLED)
        self.assertEqual(self.task.status, DepartmentalTask.Status.REOPENED)
        self.assertEqual(self.incident.tasks.count(), 2)
        self.assertEqual([entry[0] for entry in self.new_entries(last_id)], [self.incident, self.task])

    def test_resolved_tasks_of_two_departments_are_reopened(self):
        self.answer(False)
        second = self.add_task()
        accept_task(self.other_officer, second)
        self.finish(self.other_officer, second)
        self.finish(self.officer, self.task)
        self.reload()
        self.assertEqual(self.incident.status, Incident.Status.RESOLVED)

        last_id = self.last_entry_id()
        self.assert_answer(self.answer(False), REOPENED)
        self.assertEqual(self.new_entries(last_id), [
            (self.incident, "Resolved", "Reopened", self.citizen, None),
            (self.task, "Resolved", "Reopened", self.citizen, None),
            (second, "Resolved", "Reopened", self.citizen, None),
        ])
        self.assertEqual(self.incident.tasks.count(), 2)

    def test_earlier_confirmations_are_cleared(self):
        second = self.add_report(self.other_citizen)
        self.assert_answer(self.answer(True), CONFIRMED)
        self.assert_answer(self.answer(False, self.other_citizen), REOPENED)
        second.refresh_from_db()
        self.assertEqual((self.report.is_confirmed, second.is_confirmed), (False, False))

    def test_full_cycle_ends_closed_with_the_same_task(self):
        first_time, task_id = self.incident.resolved_at, self.task.id
        self.assert_answer(self.answer(False), REOPENED)
        self.finish(self.officer, self.task, "Cable replaced")
        self.assert_answer(self.answer(True), CLOSED)
        self.assertGreater(self.incident.resolved_at, first_time)
        self.assertEqual(self.incident.tasks.get().id, task_id)
        self.assertEqual((self.task.status, self.task.work_note), ("Resolved", "Cable replaced"))

    def test_citizen_can_reopen_twice(self):
        for _ in range(2):
            self.assert_answer(self.answer(False), REOPENED)
            self.assertEqual(self.task.status, DepartmentalTask.Status.REOPENED)
            self.finish(self.officer, self.task)
        self.reload()
        self.assertEqual(self.incident.status, Incident.Status.RESOLVED)
        self.assertEqual(self.incident.tasks.count(), 1)
        self.assertEqual(self.incident.history.filter(to_status="Reopened", task=None).count(), 2)


class RespondNotAllowedTests(RespondTestCase):
    """T-07: every refused answer leaves the database unchanged."""

    def assert_refused(self, response, key):
        self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(list(response.json()), [key])
        self.assertEqual(self.snapshot(), self.before)

    def test_incident_must_be_resolved(self):
        for status in Incident.Status.values:
            if status == Incident.Status.RESOLVED:
                continue
            Incident.objects.filter(id=self.incident.id).update(status=status)
            self.before = self.snapshot()
            for resolved in (True, False):
                with self.subTest(status=status, resolved=resolved):
                    self.assert_refused(self.answer(resolved), "detail")

    def test_citizen_who_confirmed_cannot_answer_again(self):
        self.add_report(self.other_citizen)
        self.assert_answer(self.answer(True), CONFIRMED)
        self.before = self.snapshot()
        for resolved in (True, False):
            with self.subTest(resolved=resolved):
                self.assert_refused(self.answer(resolved), "detail")

    def test_resolved_must_be_a_boolean(self):
        self.before = self.snapshot()
        client = self.client_for(self.citizen)
        bodies = [{}] + [{"resolved": value} for value in (None, "maybe", "", [], [True], {}, {"a": True})]
        for body in bodies:
            with self.subTest(body=body):
                self.assert_refused(client.post(self.url, body, format="json"), "resolved")

    def test_form_data_without_resolved(self):
        self.before = self.snapshot()
        client = self.client_for(self.citizen)
        form = "application/x-www-form-urlencoded"
        self.assert_refused(client.post(self.url, "", content_type=form), "resolved")
        self.assert_refused(client.post(self.url, "other=1", content_type=form), "resolved")
        self.assert_refused(client.post(self.url, {}, format="multipart"), "resolved")
        self.assert_refused(client.post(self.url, {"other": "1"}, format="multipart"), "resolved")

    def test_form_data_with_resolved_works(self):
        response = self.client_for(self.citizen).post(
            self.url, "resolved=true", content_type="application/x-www-form-urlencoded",
        )
        self.assert_answer(response, CLOSED)

    def test_json_that_cannot_be_read(self):
        self.before = self.snapshot()
        response = self.client_for(self.citizen).post(self.url, "{", content_type="application/json")
        self.assert_refused(response, "detail")


class RespondAccessTests(RespondTestCase):
    """T-07, NFR-02: only a citizen with a report on the incident may answer."""

    def assert_denied(self, client, status, url=None, body=None):
        before = self.snapshot()
        for data in ({"resolved": True}, {"resolved": False}) if body is None else (body,):
            response = client.post(url or self.url, data, format="json")
            self.assertEqual(response.status_code, status)
            self.assertEqual(list(response.json()), ["detail"])
        self.assertEqual(self.snapshot(), before)

    def test_no_token(self):
        self.assert_denied(APIClient(), 401)

    def test_officer_administrator_and_unlinked_citizen(self):
        for user in (self.officer, self.admin, self.other_citizen):
            with self.subTest(user=user.email):
                self.assert_denied(self.client_for(user), 403)

    def test_unlinked_citizen_with_wrong_data(self):
        for body in ({}, {"resolved": "maybe"}):
            self.assert_denied(self.client_for(self.other_citizen), 403, body=body)

    def test_unknown_incident(self):
        url = reverse("incident-respond", args=[self.incident.id + 1000])
        self.assert_denied(self.client_for(self.citizen), 404, url=url)

    def test_other_methods(self):
        client, before = self.client_for(self.citizen), self.snapshot()
        for method in ("get", "put", "patch", "delete"):
            with self.subTest(method=method):
                self.assertEqual(getattr(client, method)(self.url).status_code, 405)
        self.assertEqual(self.snapshot(), before)

    def test_answer_holds_no_personal_data(self):
        self.add_report(self.other_citizen)
        for citizen, resolved in ((self.citizen, True), (self.other_citizen, False)):
            response = self.answer(resolved, citizen)
            self.assertEqual(set(response.json()), {"incident_status", "report_status"})
            for user in (self.citizen, self.other_citizen, self.officer):
                self.assertNotContains(response, user.name)
                self.assertNotContains(response, user.email)


class RespondTransactionTests(RespondTestCase):
    """T-07, NFR-03: everything is saved, or nothing."""

    def assert_rollback(self, resolved, entries):
        """Fail at the last of the expected history entries."""
        before, calls = self.snapshot(), []

        def fail_at_the_last_entry(*args, **kwargs):
            calls.append(args)
            if len(calls) == entries:
                raise RuntimeError("forced history failure")
            return record_status_change(*args, **kwargs)

        with patch("incidents.services.record_status_change", side_effect=fail_at_the_last_entry):
            with self.assertRaisesMessage(RuntimeError, "forced history failure"):
                self.answer(resolved)
        self.assertEqual(self.snapshot(), before)

    def test_closing_rolls_back(self):
        self.assert_rollback(True, entries=2)

    def test_reopening_rolls_back(self):
        self.assert_rollback(False, entries=2)

    def test_incident_and_report_are_checked_again_under_the_lock(self):
        with self.assertRaises(NotFound):
            respond_to_resolution(self.citizen, Incident(id=self.incident.id + 1000), True)
        self.add_report(self.other_citizen)
        Report.objects.filter(id=self.report.id).update(citizen=self.other_citizen)
        before = self.snapshot()
        with self.assertRaises(PermissionDenied):
            respond_to_resolution(self.citizen, self.incident, True)
        self.assertEqual(self.snapshot(), before)


class RespondReportDetailTests(RespondTestCase):
    """T-07 with T-05: the report detail after an answer."""

    def get_detail(self):
        response = self.client_for(self.citizen).get(reverse("report-detail", args=[self.report.id]))
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_detail_after_closing(self):
        self.assertIs(self.get_detail()["can_respond"], True)
        self.answer(True)
        body = self.get_detail()
        self.assertEqual((body["status"], body["incident"]["status"]), ("Closed", "Closed"))
        self.assertIs(body["is_confirmed"], True)
        self.assertIs(body["can_respond"], False)

    def test_detail_after_reopening(self):
        self.answer(False)
        self.assertIs(self.get_detail()["can_respond"], False)
        start_task(self.officer, self.task)
        self.assertIs(self.get_detail()["can_respond"], False)
        resolve_task(self.officer, self.task, "Cable replaced")
        self.assertIs(self.get_detail()["can_respond"], True)


class RespondConcurrencyTests(RespondFixtures, APITransactionTestCase):
    """Both requests pass the checks of the view before either takes real PostgreSQL locks."""

    def setUp(self):
        self.load_demo()
        self.make_resolved()

    def race(self, *answers):
        """Send two (citizen, resolved) answers together and return their status codes in the same order."""
        self.assertEqual(connection.vendor, "postgresql")
        ready = Barrier(2, timeout=10)

        def synchronized_respond(citizen, incident, resolved):
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute("SET LOCAL lock_timeout = '10s'")
                ready.wait()
                return respond_to_resolution(citizen, incident, resolved)

        def send(citizen, resolved):
            try:
                return self.answer(resolved, citizen).status_code
            finally:
                connections.close_all()

        last_id = self.last_entry_id()
        with patch("incidents.views.respond_to_resolution", synchronized_respond):
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [pool.submit(send, *answer) for answer in answers]
                codes = [future.result(timeout=25) for future in futures]
        self.reload()
        self.moves = [(entry[0], entry[2]) for entry in self.new_entries(last_id)]
        return codes

    def test_same_citizen_sends_solved_twice(self):
        codes = self.race((self.citizen, True), (self.citizen, True))
        self.assertEqual(sorted(codes), [200, 400])
        self.assertEqual(self.moves, [(self.incident, "Closed"), (self.report, "Closed")])

    def test_same_citizen_sends_both_answers(self):
        codes = self.race((self.citizen, True), (self.citizen, False))
        self.assertEqual(sorted(codes), [200, 400])
        if codes[0] == 200:
            expected = ("Closed", "Closed", True, "Resolved")
            moves = [(self.incident, "Closed"), (self.report, "Closed")]
        else:
            expected = ("Reopened", "LinkedToIncident", False, "Reopened")
            moves = [(self.incident, "Reopened"), (self.task, "Reopened")]
        self.assertEqual(
            (self.incident.status, self.report.status, self.report.is_confirmed, self.task.status), expected,
        )
        self.assertEqual(self.incident.resolved_at is None, codes[1] == 200)
        self.assertEqual(self.moves, moves)

    def test_two_citizens_confirm_together(self):
        second = self.add_report(self.other_citizen)
        codes = self.race((self.citizen, True), (self.other_citizen, True))
        self.assertEqual(codes, [200, 200])
        second.refresh_from_db()
        self.assertEqual(self.incident.status, Incident.Status.CLOSED)
        self.assertEqual((self.report.is_confirmed, second.is_confirmed), (True, True))
        self.assertEqual(
            self.moves, [(self.incident, "Closed"), (self.report, "Closed"), (second, "Closed")],
        )
