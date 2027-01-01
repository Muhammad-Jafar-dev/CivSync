"""
API layer: Reports module (UC-04 to UC-06). Routes of this module.
"""

from django.urls import path

from .views import ReportDetailView, ReportListView

urlpatterns = [
    path("", ReportListView.as_view(), name="report-list"),
    path("<int:report_id>/", ReportDetailView.as_view(), name="report-detail"),
]
