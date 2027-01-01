"""
API layer: Incidents module (UC-07, UC-10, UC-11, UC-19, UC-21).

Views receive requests, check permissions, validate input with a serializer,
call one function in services.py and return JSON. No business rules here.
"""
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsCitizen

from .permissions import IsLinkedCitizen
from .serializers import RespondResultSerializer, RespondSerializer
from .services import get_incident, respond_to_resolution


class RespondView(APIView):
    permission_classes = (IsCitizen, IsLinkedCitizen)

    def post(self, request, incident_id):
        """UC-07: the citizen answers Solved or Still unresolved."""
        incident = get_incident(incident_id)
        if incident is None:
            raise NotFound("Incident not found.")
        self.check_object_permissions(request, incident)
        serializer = RespondSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        report = respond_to_resolution(request.user, incident, **serializer.validated_data)
        return Response(RespondResultSerializer(report).data)
