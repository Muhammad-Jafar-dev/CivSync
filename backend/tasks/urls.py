"""
API layer: Tasks module (UC-08, UC-09, UC-12, UC-13, UC-20). Routes of this module.
"""

from django.urls import path

from .views import TaskListView

urlpatterns = [
    path("", TaskListView.as_view(), name="task-list"),
]
