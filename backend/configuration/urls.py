"""
API layer: Configuration module (UC-14 to UC-18). Routes of this module.
"""

from django.urls import path

from .views import CategoryListView

urlpatterns = [
    path("categories/", CategoryListView.as_view(), name="category-list"),
]
