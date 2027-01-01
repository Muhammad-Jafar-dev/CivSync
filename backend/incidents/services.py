"""
Business logic layer: Incidents module (UC-07, UC-10, UC-11, UC-19, UC-21).

All workflow rules of this module go here: shared incidents, linking, unlinking, review, confirmation, closing and status history.
Steps that must succeed together run inside one database transaction.
"""
from django.db.models import Q

from .models import Incident, StatusHistory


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
