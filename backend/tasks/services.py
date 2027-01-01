"""
Business logic layer: Tasks module (UC-08, UC-09, UC-12, UC-13, UC-20).

All workflow rules of this module go here: departmental task processing, task return, department requests and added tasks.
Steps that must succeed together run inside one database transaction.
"""
from django.db import transaction
from django.db.models import Count
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from incidents.models import Incident, StatusHistory
from incidents.services import record_status_change

from .models import DepartmentalTask


def create_task(incident, department, changed_by):
    """UC-04: give the incident to a department as an Assigned task, with its first history entry."""
    task = DepartmentalTask.objects.create(
        incident=incident, department=department, status=DepartmentalTask.Status.ASSIGNED,
    )
    record_status_change(incident, changed_by, None, task.status, task=task)
    return task


def get_department_tasks(officer):
    """UC-08: list every task of the officer's department, newest first."""
    if officer.department_id is None:
        raise PermissionDenied("No department assigned.")

    return (
        DepartmentalTask.objects.filter(department_id=officer.department_id)
        .select_related("incident__category")
        .annotate(report_count=Count("incident__reports"))
        .order_by("-created_at", "-id")
    )


def get_task(task_id):
    """UC-08: load the task and its incident, or None for an unknown id."""
    return (
        DepartmentalTask.objects.select_related("department", "incident__category")
        .filter(pk=task_id).first()
    )


def get_officer_history(incident):
    """Officers see incident and task changes only, including other departments."""
    return (
        StatusHistory.objects.filter(incident=incident, report__isnull=True)
        .select_related("task__department").order_by("changed_at", "id")
    )


def get_other_departments(task):
    return (
        task.incident.tasks.exclude(department_id=task.department_id)
        .select_related("department").order_by("id")
    )


def _lock_task(officer, task):
    """UC-09 and future T-07 must lock the incident before any task rows."""
    try:
        incident = Incident.objects.select_for_update().get(pk=task.incident_id)
        locked = DepartmentalTask.objects.select_for_update().get(pk=task.pk, incident=incident)
    except (Incident.DoesNotExist, DepartmentalTask.DoesNotExist):
        raise NotFound("Task not found.")
    if not officer.department_id or locked.department_id != officer.department_id:
        raise PermissionDenied()
    locked.incident = incident
    return locked


def _change_task_status(task, officer, allowed, target, note=None):
    if task.status not in allowed:
        raise ValidationError({"detail": "Action not allowed from the current task status."})
    previous = task.status
    task.status = target
    task.save()
    record_status_change(task.incident, officer, previous, target, task=task, note=note)


def _change_incident_status(incident, officer, target):
    previous = incident.status
    incident.status = target
    incident.save()
    record_status_change(incident, officer, previous, target)


@transaction.atomic
def accept_task(officer, task):
    task = _lock_task(officer, task)
    status = DepartmentalTask.Status
    _change_task_status(task, officer, (status.ASSIGNED,), status.ACCEPTED)
    if task.incident.status == Incident.Status.OPEN:
        _change_incident_status(task.incident, officer, Incident.Status.IN_PROGRESS)
    return task


@transaction.atomic
def start_task(officer, task, field_staff_name="", note=""):
    """Start or resume without clearing a previous resolution note."""
    task = _lock_task(officer, task)
    if field_staff_name:
        task.field_staff_name = field_staff_name
    status = DepartmentalTask.Status
    _change_task_status(task, officer, (status.ACCEPTED, status.REOPENED), status.IN_PROGRESS, note or None)
    if task.incident.status == Incident.Status.REOPENED:
        _change_incident_status(task.incident, officer, Incident.Status.IN_PROGRESS)
    return task


@transaction.atomic
def resolve_task(officer, task, work_note):
    """Resolve the incident once, when its last outstanding task finishes."""
    task = _lock_task(officer, task)
    status = DepartmentalTask.Status
    task.work_note = work_note
    _change_task_status(task, officer, (status.IN_PROGRESS,), status.RESOLVED, work_note)

    incident = task.incident
    outstanding = incident.tasks.exclude(status__in=(status.RESOLVED, status.CANCELLED))
    if incident.status == Incident.Status.IN_PROGRESS and not outstanding.exists():
        incident.resolved_at = timezone.now()
        _change_incident_status(incident, officer, Incident.Status.RESOLVED)
    return task
