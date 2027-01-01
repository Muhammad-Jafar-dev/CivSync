"""
API layer: Tasks module (UC-08, UC-09, UC-12, UC-13, UC-20). Routes of this module.
"""

from django.urls import path

from .views import AcceptTaskView, ResolveTaskView, StartTaskView, TaskDetailView, TaskListView

urlpatterns = [
    path("", TaskListView.as_view(), name="task-list"),
    path("<int:task_id>/", TaskDetailView.as_view(), name="task-detail"),
    path("<int:task_id>/accept/", AcceptTaskView.as_view(), name="task-accept"),
    path("<int:task_id>/start/", StartTaskView.as_view(), name="task-start"),
    path("<int:task_id>/resolve/", ResolveTaskView.as_view(), name="task-resolve"),
]
