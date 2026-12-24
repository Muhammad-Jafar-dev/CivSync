"""Data access layer. Configuration module: departments, categories, service areas and responsibility rules."""
from django.db import models


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "departments"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Category(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "categories"
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class ServiceArea(models.Model):
    name = models.CharField(max_length=100)
    boundary = models.JSONField(help_text="GeoJSON Polygon. Coordinates are [longitude, latitude].")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "service_areas"
        ordering = ["name"]

    def __str__(self):
        return self.name


class ResponsibilityRule(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="rules")
    service_area = models.ForeignKey(ServiceArea, on_delete=models.PROTECT, related_name="rules")
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="rules")

    class Meta:
        db_table = "responsibility_rules"
        constraints = [
            models.UniqueConstraint(
                fields=["category", "service_area"], name="one_rule_per_category_and_area"
            )
        ]

    def __str__(self):
        return f"{self.category} in {self.service_area} -> {self.department}"
