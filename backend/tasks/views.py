"""
API layer: Tasks module (UC-08, UC-09, UC-12, UC-13, UC-20).

Views receive requests, check permissions, validate input with a serializer,
call one function in services.py and return JSON. No business rules here.
"""
from django.db import transaction
from rest_framework.exceptions import NotFound
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsDepartmentOfficer

from .permissions import IsTaskDepartment
from .serializers import (
    AcceptTaskSerializer,
    ResolveTaskSerializer,
    StartTaskSerializer,
    TaskDetailSerializer,
    TaskListSerializer,
)
from .services import accept_task, get_department_tasks, get_task, resolve_task, start_task


class TaskListView(APIView):
    permission_classes = (IsDepartmentOfficer, IsTaskDepartment)

    def get(self, request):
        """UC-08: the officer's department tasks, 20 per page."""
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(get_department_tasks(request.user), request, view=self)
        return paginator.get_paginated_response(TaskListSerializer(page, many=True).data)


class TaskObjectView(APIView):
    permission_classes = (IsDepartmentOfficer, IsTaskDepartment)

    def get_object(self, request, task_id):
        task = get_task(task_id)
        if task is None:
            raise NotFound("Task not found.")
        self.check_object_permissions(request, task)
        return task


class TaskDetailView(TaskObjectView):
    def get(self, request, task_id):
        task = self.get_object(request, task_id)
        return Response(TaskDetailSerializer(task).data)


class TaskActionView(TaskObjectView):
    # Keep the incident locked until the response history and department summaries are read.
    @transaction.atomic
    def post(self, request, task_id):
        task = self.get_object(request, task_id)
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = self.action(request.user, task, **serializer.validated_data)
        return Response(TaskDetailSerializer(updated).data)


class AcceptTaskView(TaskActionView):
    serializer_class = AcceptTaskSerializer
    action = staticmethod(accept_task)


class StartTaskView(TaskActionView):
    serializer_class = StartTaskSerializer
    action = staticmethod(start_task)


class ResolveTaskView(TaskActionView):
    serializer_class = ResolveTaskSerializer
    action = staticmethod(resolve_task)
