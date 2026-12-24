from django import forms
from django.contrib import admin

from .models import Category, Department, ResponsibilityRule, ServiceArea
from .services import find_overlapping_area, validate_boundary


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "description", "is_active")
    list_filter = ("is_active",)


class ServiceAreaForm(forms.ModelForm):
    class Meta:
        model = ServiceArea
        fields = "__all__"

    def clean(self):
        cleaned = super().clean()
        boundary = cleaned.get("boundary")
        if boundary is None:
            return cleaned
        problems = validate_boundary(boundary)
        if problems:
            raise forms.ValidationError(problems)
        if cleaned.get("is_active", True):
            other = find_overlapping_area(boundary, exclude_id=self.instance.pk)
            if other:
                raise forms.ValidationError(f"This area overlaps the service area {other.name}.")
        return cleaned


@admin.register(ServiceArea)
class ServiceAreaAdmin(admin.ModelAdmin):
    form = ServiceAreaForm
    list_display = ("name", "is_active")
    list_filter = ("is_active",)


@admin.register(ResponsibilityRule)
class ResponsibilityRuleAdmin(admin.ModelAdmin):
    list_display = ("category", "service_area", "department")
    list_filter = ("service_area", "category", "department")
