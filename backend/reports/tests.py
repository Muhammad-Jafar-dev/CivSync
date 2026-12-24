from django.db import IntegrityError, transaction
from django.test import TestCase

from accounts.models import User
from configuration.models import Category
from incidents.models import Incident

from .models import Photo, Report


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
