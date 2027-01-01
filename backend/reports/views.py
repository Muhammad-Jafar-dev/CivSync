"""
API layer: Reports module (UC-04 to UC-06).

Views receive requests, check permissions, validate input with a serializer,
call one function in services.py and return JSON. No business rules here.
"""
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsCitizen

from .permissions import IsReportOwner
from .serializers import (
    ReportDetailSerializer,
    ReportListSerializer,
    SubmitReportSerializer,
    SubmittedReportSerializer,
)
from .services import get_my_reports, get_report, submit_report


class ReportListView(APIView):
    permission_classes = (IsCitizen,)

    def get(self, request):
        """UC-06: the citizen's own reports, 20 per page."""
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(get_my_reports(request.user), request, view=self)
        return paginator.get_paginated_response(ReportListSerializer(page, many=True).data)

    def post(self, request):
        """UC-04: submit a report."""
        serializer = SubmitReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        report = submit_report(request.user, **serializer.validated_data)
        return Response(SubmittedReportSerializer(report).data, status=status.HTTP_201_CREATED)


class ReportDetailView(APIView):
    permission_classes = (IsCitizen, IsReportOwner)

    def get(self, request, report_id):
        """UC-06: one report of the citizen with its tasks and history."""
        report = get_report(report_id)
        if report is None:
            raise NotFound("Report not found.")
        self.check_object_permissions(request, report)
        return Response(ReportDetailSerializer(report).data)
