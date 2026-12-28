"""
API layer: Configuration module (UC-14 to UC-18).

Views receive requests, check permissions, validate input with a serializer,
call one function in services.py and return JSON. No business rules here.
"""
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import CategorySerializer
from .services import get_active_categories


class CategoryListView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        categories = get_active_categories()
        return Response(CategorySerializer(categories, many=True).data)
