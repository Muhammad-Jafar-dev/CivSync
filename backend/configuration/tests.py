from datetime import timedelta

from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from accounts.models import User

from .models import Category, Department, ResponsibilityRule, ServiceArea
from .services import find_department, find_overlapping_area, validate_boundary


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


class FindDepartmentTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Garbage", description="x")
        self.area, self.department = self.make_area("B", 73.0)

    def make_area(self, name, x):
        """Create a square area that starts at longitude x, with its own department and rule."""
        area = ServiceArea.objects.create(name=name, boundary=square(x, 33.6))
        department = Department.objects.create(name=f"Department {name}")
        ResponsibilityRule.objects.create(category=self.category, service_area=area, department=department)
        return area, department

    def test_pin_on_the_border_counts_as_inside(self):
        self.assertEqual(find_department(self.category, 33.605, 73.0), self.department)

    def test_pin_on_a_shared_border_goes_to_the_area_created_first(self):
        self.make_area("A", 73.01)
        self.assertEqual(find_department(self.category, 33.605, 73.01), self.department)

    def test_inactive_service_area_is_skipped(self):
        self.assertEqual(find_department(self.category, 33.605, 73.005), self.department)
        self.area.is_active = False
        self.area.save()
        self.assertIsNone(find_department(self.category, 33.605, 73.005))


class CategoryListTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.citizen = User.objects.create_user("citizen@example.com", "Citizen")
        cls.category = Category.objects.create(name="Water", description="Leaking pipes")

    def setUp(self):
        self.url = reverse("category-list")
        self.authorize(AccessToken.for_user(self.citizen))

    def authorize(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def categories(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.json(), list)
        return response.json()

    def test_citizen_access(self):
        self.assertEqual(self.url, "/api/configuration/categories/")
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_officer_access(self):
        officer = User.objects.create_user(
            "officer@example.com", "Officer", role=User.Role.DEPARTMENT_OFFICER,
            department=Department.objects.create(name="Works"),
        )
        self.authorize(AccessToken.for_user(officer))
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_administrator_access(self):
        admin = User.objects.create_superuser("admin@example.com", "Admin")
        self.authorize(AccessToken.for_user(admin))
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_missing_token(self):
        self.client.credentials()
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def test_invalid_token(self):
        self.authorize("invalid")
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def test_expired_token(self):
        token = AccessToken.for_user(self.citizen)
        token.set_exp(lifetime=timedelta(minutes=-5))
        self.authorize(token)
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def test_account_deactivated_after_token_issued(self):
        self.citizen.is_active = False
        self.citizen.save(update_fields=["is_active"])
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def test_database_values(self):
        category = self.category
        self.assertEqual(self.categories(), [
            {"id": category.pk, "name": category.name, "description": category.description}
        ])

    def test_inactive_category_excluded(self):
        Category.objects.create(name="Roads", description="Potholes", is_active=False)
        self.assertEqual([row["id"] for row in self.categories()], [self.category.pk])

    def test_active_other_included(self):
        other = Category.objects.create(name="Other", description="Unlisted issue")
        self.assertIn(other.pk, [row["id"] for row in self.categories()])

    def test_inactive_other_excluded(self):
        Category.objects.create(name="Other", description="Unlisted issue", is_active=False)
        self.assertEqual([row["id"] for row in self.categories()], [self.category.pk])

    def test_exact_fields(self):
        for row in self.categories():
            self.assertEqual(set(row), {"id", "name", "description"})

    def test_alphabetical_order(self):
        Category.objects.create(name="Roads", description="Potholes")
        Category.objects.create(name="Lights", description="Broken lamps")
        self.assertEqual([row["name"] for row in self.categories()], ["Lights", "Roads", "Water"])

    def test_other_is_last_even_when_it_sorts_before_roads_and_water(self):
        Category.objects.create(name="Other", description="Unlisted issue")
        Category.objects.create(name="Roads", description="Potholes")
        self.assertEqual([row["name"] for row in self.categories()], ["Roads", "Water", "Other"])

    def test_no_active_categories(self):
        Category.objects.update(is_active=False)
        self.assertEqual(self.categories(), [])

    def test_all_categories_in_one_array(self):
        for number in range(20):
            Category.objects.create(name=f"Issue {number}", description="Test issue")
        expected = list(Category.objects.values_list("pk", flat=True))
        self.assertEqual([row["id"] for row in self.categories()], expected)

    def test_writes_rejected(self):
        for method in ("post", "put", "patch", "delete"):
            with self.subTest(method=method):
                response = getattr(self.client, method)(self.url, {"name": "Changed"}, format="json")
                self.assertEqual(response.status_code, 405)

    def test_requests_leave_categories_unchanged(self):
        Category.objects.create(name="Roads", description="Potholes", is_active=False)
        before = list(Category.objects.values())
        for method in ("get", "post", "put", "patch", "delete"):
            with self.subTest(method=method):
                getattr(self.client, method)(self.url)
                self.assertEqual(list(Category.objects.values()), before)
