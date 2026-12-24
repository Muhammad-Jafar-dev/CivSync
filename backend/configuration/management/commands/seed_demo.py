"""
Load the demonstration configuration and demo accounts.

Usage:  python manage.py seed_demo
It can be run again safely: existing records are updated, not duplicated.
The password for every demo account comes from DEMO_PASSWORD in the .env file.
"""
import json
import os
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User
from configuration.models import Category, Department, ResponsibilityRule, ServiceArea
from configuration.services import find_overlapping_area, validate_boundary

DATA_FILE = Path(__file__).resolve().parents[2] / "fixtures" / "demo_data.json"


class Command(BaseCommand):
    help = "Load demo departments, categories, service areas, rules and accounts."

    def handle(self, *args, **options):
        password = os.environ.get("DEMO_PASSWORD")
        if not password:
            raise CommandError("Set DEMO_PASSWORD in backend/.env before running seed_demo.")
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))

        with transaction.atomic():
            departments = {
                d["code"]: Department.objects.update_or_create(name=d["name"], defaults={"is_active": True})[0]
                for d in data["departments"]
            }
            categories = {
                c["code"]: Category.objects.update_or_create(
                    name=c["name"], defaults={"description": c["description"], "is_active": True}
                )[0]
                for c in data["categories"]
            }
            areas = {}
            for a in data["service_areas"]:
                problems = validate_boundary(a["boundary"])
                if problems:
                    raise CommandError(f"{a['name']}: {problems[0]}")
                existing = ServiceArea.objects.filter(name=a["name"]).first()
                other = find_overlapping_area(a["boundary"], exclude_id=existing.id if existing else None)
                if other:
                    raise CommandError(f"{a['name']} overlaps {other.name}.")
                areas[a["code"]] = ServiceArea.objects.update_or_create(
                    name=a["name"], defaults={"boundary": a["boundary"], "is_active": True}
                )[0]
            for r in data["rules"]:
                ResponsibilityRule.objects.update_or_create(
                    category=categories[r["category"]],
                    service_area=areas[r["service_area"]],
                    defaults={"department": departments[r["department"]]},
                )
            for acc in data["accounts"]:
                user, _ = User.objects.update_or_create(
                    email=acc["email"],
                    defaults={
                        "name": acc["name"],
                        "role": acc["role"],
                        "department": departments.get(acc.get("department")),
                        "is_active": True,
                    },
                )
                user.set_password(password)
                user.save()

        self.stdout.write(self.style.SUCCESS(
            f"Loaded {len(departments)} departments, {len(categories)} categories, "
            f"{len(areas)} service areas, {len(data['rules'])} rules and {len(data['accounts'])} accounts."
        ))
