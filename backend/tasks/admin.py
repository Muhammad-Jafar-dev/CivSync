from django.contrib import admin

from .models import DepartmentalTask, DepartmentRequest


@admin.register(DepartmentalTask)
class DepartmentalTaskAdmin(admin.ModelAdmin):
    list_display = ("id", "incident", "department", "status", "created_at")
    list_filter = ("status", "department")


@admin.register(DepartmentRequest)
class DepartmentRequestAdmin(admin.ModelAdmin):
    list_display = ("incident", "department", "requested_by", "status", "created_at")
    list_filter = ("status",)
