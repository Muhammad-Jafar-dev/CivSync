"""
API layer: Reports module (UC-04 to UC-06). Routes of this module.
"""

from django.urls import path

from .views import ReportListView

urlpatterns = [
    path("", ReportListView.as_view(), name="report-list"),
]
