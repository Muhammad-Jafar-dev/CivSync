"""
API layer: Tasks module (UC-08, UC-09, UC-12, UC-13, UC-20).

Views receive requests, check permissions, validate input with a serializer,
call one function in services.py and return JSON. No business rules here.
"""
from rest_framework.pagination import PageNumberPagination
from rest_framework.views import APIView

from accounts.permissions import IsDepartmentOfficer

from .serializers import TaskListSerializer
from .services import get_department_tasks


class TaskListView(APIView):
    permission_classes = (IsDepartmentOfficer,)

    def get(self, request):
        """UC-08: the officer's department tasks, 20 per page."""
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(get_department_tasks(request.user), request, view=self)
        return paginator.get_paginated_response(TaskListSerializer(page, many=True).data)
