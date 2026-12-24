from django.contrib import admin

from .models import Photo, Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("reference_number", "citizen", "incident", "status", "submitted_at")
    list_filter = ("status",)
    search_fields = ("reference_number", "description")


admin.site.register(Photo)
