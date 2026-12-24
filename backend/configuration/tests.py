from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Category, Department, ResponsibilityRule, ServiceArea
from .services import find_overlapping_area, validate_boundary


def square(x, y, size=0.01):
    return {"type": "Polygon", "coordinates": [[[x, y], [x + size, y], [x + size, y + size], [x, y + size], [x, y]]]}


class ServiceAreaTests(TestCase):
    def test_valid_boundary_has_no_problems(self):
        self.assertEqual(validate_boundary(square(73.0, 33.6)), [])

    def test_non_polygon_is_rejected(self):
        self.assertTrue(validate_boundary({"type": "Point", "coordinates": [73.0, 33.6]}))

    def test_overlapping_area_is_found(self):
        ServiceArea.objects.create(name="A", boundary=square(73.0, 33.6))
        self.assertIsNotNone(find_overlapping_area(square(73.005, 33.605)))

    def test_touching_area_is_not_an_overlap(self):
        ServiceArea.objects.create(name="A", boundary=square(73.0, 33.6))
        self.assertIsNone(find_overlapping_area(square(73.01, 33.6)))


class ResponsibilityRuleTests(TestCase):
    def test_only_one_rule_per_category_and_area(self):
        cat = Category.objects.create(name="Garbage", description="x")
        area = ServiceArea.objects.create(name="A", boundary=square(73.0, 33.6))
        d1 = Department.objects.create(name="D1")
        d2 = Department.objects.create(name="D2")
        ResponsibilityRule.objects.create(category=cat, service_area=area, department=d1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ResponsibilityRule.objects.create(category=cat, service_area=area, department=d2)
