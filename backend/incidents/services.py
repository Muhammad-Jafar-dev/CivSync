"""
Business logic layer: Incidents module (UC-07, UC-10, UC-11, UC-19, UC-21).

All workflow rules of this module go here: shared incidents, linking, unlinking, review, confirmation, closing and status history.
Steps that must succeed together run inside one database transaction.
"""
from .models import StatusHistory


def record_status_change(incident, changed_by, from_status, to_status, report=None, task=None, note=None):
    """
    Save one status history entry (DEC-028).

    Give the report or the task whose status changed. Without them, the entry is about the incident.
    """
    return StatusHistory.objects.create(
        incident=incident, report=report, task=task, changed_by=changed_by,
        from_status=from_status, to_status=to_status, note=note,
    )
