"""
API layer: Incidents module (UC-07, UC-10, UC-11, UC-19, UC-21). Routes of this module.
"""

from django.urls import path

from .views import RespondView

urlpatterns = [
    path("<int:incident_id>/respond/", RespondView.as_view(), name="incident-respond"),
]
