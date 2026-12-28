"""
API layer: Configuration module (UC-14 to UC-18).

Serializers validate request data and shape response data.
"""
from rest_framework import serializers

from .models import Category


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "description")
        read_only_fields = fields
