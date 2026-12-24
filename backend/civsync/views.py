"""API layer: health check used by the frontend to test the connection (WBS 3.5)."""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    """Used by the frontend to check that it can reach the API."""
    return Response({"status": "ok", "service": "CivSync API"})
