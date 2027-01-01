"""
API layer: Reports module (UC-04 to UC-06).

Views receive requests, check permissions, validate input with a serializer,
call one function in services.py and return JSON. No business rules here.
"""
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsCitizen

from .serializers import SubmitReportSerializer, SubmittedReportSerializer
from .services import submit_report


class ReportListView(APIView):
    permission_classes = (IsCitizen,)

    def post(self, request):
        """UC-04: submit a report."""
        serializer = SubmitReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        report = submit_report(request.user, **serializer.validated_data)
        return Response(SubmittedReportSerializer(report).data, status=status.HTTP_201_CREATED)
