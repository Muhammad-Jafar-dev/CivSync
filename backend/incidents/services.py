"""
Business logic layer: Incidents module (UC-07, UC-10, UC-11, UC-19, UC-21).

All workflow rules of this module go here: shared incidents, linking, unlinking, review, confirmation, closing and status history.
Steps that must succeed together run inside one database transaction.
"""
from django.db import transaction
from django.db.models import Q
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from reports.models import Report
from tasks.models import DepartmentalTask

from .models import Incident, StatusHistory


def get_incident(incident_id):
    """UC-07: load the incident, or None for an unknown id."""
    return Incident.objects.filter(pk=incident_id).first()


def record_status_change(incident, changed_by, from_status, to_status, report=None, task=None, note=None):
    """
    Save one status history entry (DEC-028).

    Give the report or the task whose status changed. Without them, the entry is about the incident.
    """
    return StatusHistory.objects.create(
        incident=incident, report=report, task=task, changed_by=changed_by,
        from_status=from_status, to_status=to_status, note=note,
    )


def get_citizen_history(report):
    """
    UC-06: the history that the owner of this report may see, oldest first.

    It holds the entries of this report, of its incident and of the incident's tasks. Entries of
    other reports on the incident are left out (NFR-02). The report's own entries are found by
    report, because a merge can move the report to another incident.
    """
    return (
        StatusHistory.objects
        .filter(Q(report=report) | Q(incident=report.incident_id, report=None))
        .select_related("task__department")
        .order_by("changed_at", "id")
    )


def can_respond(report):
    """UC-07: the citizen may answer only while the incident is Resolved and not yet confirmed by them."""
    return report.incident.status == Incident.Status.RESOLVED and not report.is_confirmed


def _change_status(incident, changed_by, target, report=None, task=None):
    """Save the new status of the report, the task or the incident, with its history entry."""
    record = report or task or incident
    previous = record.status
    record.status = target
    record.save()
    record_status_change(incident, changed_by, previous, target, report=report, task=task)


@transaction.atomic
def respond_to_resolution(citizen, incident, resolved):
    """
    UC-07: save the citizen's answer to a Resolved incident (DEC-029).

    Solved closes the incident and its reports when every report is confirmed. Still unresolved
    reopens the incident and its Resolved tasks. The incident is locked first, as in the task
    actions, so two answers cannot make the same move twice (NFR-03).
    """
    incident = Incident.objects.select_for_update().filter(pk=incident.pk).first()
    if incident is None:
        raise NotFound("Incident not found.")
    reports = list(incident.reports.select_for_update().order_by("id"))
    own_reports = [report for report in reports if report.citizen_id == citizen.id]
    if not own_reports:
        raise PermissionDenied()
    if not any(can_respond(report) for report in own_reports):
        raise ValidationError({"detail": "The incident is not resolved, or you already confirmed it."})

    if resolved:
        for report in own_reports:
            report.is_confirmed = True
            report.save()
        if all(report.is_confirmed for report in reports):
            _change_status(incident, citizen, Incident.Status.CLOSED)
            for report in reports:
                _change_status(incident, citizen, Report.Status.CLOSED, report=report)
    else:
        incident.resolved_at = None
        _change_status(incident, citizen, Incident.Status.REOPENED)
        for report in reports:
            report.is_confirmed = False
            report.save()
        resolved_tasks = incident.tasks.select_for_update().filter(status=DepartmentalTask.Status.RESOLVED)
        for task in resolved_tasks.order_by("id"):
            _change_status(incident, citizen, DepartmentalTask.Status.REOPENED, task=task)
    return own_reports[0]
