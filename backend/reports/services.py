"""
Business logic layer: Reports module (UC-04 to UC-06).

All workflow rules of this module go here: report submission, nearby search, joining, routing and report tracking.
Steps that must succeed together run inside one database transaction.
"""
from decimal import Decimal

from django.db import transaction

from configuration.services import find_department
from incidents.models import Incident
from incidents.services import record_status_change
from tasks.services import create_task

from .models import Report


def round_coordinate(value):
    """Round to the 6 decimals that the database keeps (DEC-028)."""
    return Decimal(str(value)).quantize(Decimal("0.000001"))


def submit_report(citizen, category, description, latitude, longitude):
    """
    UC-04: save a new report and send it to the responsible department.

    Without a responsible department the report waits for the Administrator (DEC-011).
    Everything is saved in one transaction, so an error leaves nothing behind (NFR-03).
    """
    latitude = round_coordinate(latitude)
    longitude = round_coordinate(longitude)

    with transaction.atomic():
        incident = Incident.objects.create(
            category=category, latitude=latitude, longitude=longitude, status=Incident.Status.OPEN,
        )
        report = Report.objects.create(
            citizen=citizen, incident=incident, description=description,
            latitude=latitude, longitude=longitude, status=Report.Status.SUBMITTED,
        )
        record_status_change(incident, citizen, None, report.status, report=report)
        record_status_change(incident, citizen, None, incident.status)

        department = find_department(category, latitude, longitude)
        if department:
            create_task(incident, department, citizen)
            new_status = Report.Status.LINKED_TO_INCIDENT
        else:
            new_status = Report.Status.PENDING_ADMIN_REVIEW

        old_status = report.status
        report.status = new_status
        report.save(update_fields=["status"])
        record_status_change(incident, citizen, old_status, new_status, report=report)

    return report


def get_my_reports(citizen):
    """UC-06: only the reports of this citizen, newest first. The id keeps the pages stable when times are equal."""
    return (
        Report.objects.filter(citizen=citizen)
        .select_related("incident__category")
        .order_by("-submitted_at", "-id")
    )


def get_report(report_id):
    """UC-06: one report with its incident and category, or None."""
    return Report.objects.select_related("incident__category").filter(id=report_id).first()
