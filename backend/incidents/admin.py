from django.contrib import admin

from .models import Incident, StatusHistory


class StatusHistoryInline(admin.TabularInline):
    model = StatusHistory
    extra = 0
    readonly_fields = ("report", "task", "changed_by", "from_status", "to_status", "note", "changed_at")
    can_delete = False


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ("id", "category", "status", "created_at")
    list_filter = ("status", "category")
    inlines = [StatusHistoryInline]
