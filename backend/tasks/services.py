"""
Business logic layer: Tasks module (UC-08, UC-09, UC-12, UC-13, UC-20).

All workflow rules of this module go here: departmental task processing, task return, department requests and added tasks.
Steps that must succeed together run inside one database transaction.
"""
from incidents.services import record_status_change

from .models import DepartmentalTask


def create_task(incident, department, changed_by):
    """UC-04: give the incident to a department as an Assigned task, with its first history entry."""
    task = DepartmentalTask.objects.create(
        incident=incident, department=department, status=DepartmentalTask.Status.ASSIGNED,
    )
    record_status_change(incident, changed_by, None, task.status, task=task)
    return task
